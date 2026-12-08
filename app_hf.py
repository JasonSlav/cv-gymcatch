# WARNING: Logic mirrors the Flask UI app. Sync required jika mengubah route di salah satu.
# TODO: extract to src/services/ post-demo.
# DB via src.db (SQLAlchemy dual-dialect); init_db() dipanggil module-level di bawah.

"""JSON API GymCatch untuk Hugging Face Spaces (Gradio Server mode).

Endpoint:
- GET  /                            -> health check JSON
- POST /api/register                -> buat user
- POST /api/login                   -> signed bearer token
- POST /api/forgot-password         -> token reset password (mode simulasi)
- POST /api/reset-password          -> ganti password via token reset
- GET  /api/me                      -> profil + kuota
- POST /api/profile                 -> update profil / email / password
- POST /api/analyze                 -> analisis video + Supabase/local storage
- GET  /api/history                 -> 50 riwayat terakhir
- POST /api/rename/<job_id>         -> ubah nama tampilan riwayat
- GET  /api/result/<job_id>         -> detail satu riwayat
- GET  /api/download/<job_id>/<file> -> file hasil (local) / redirect signed URL
- POST /api/delete/<job_id>         -> hapus riwayat + artefak

Jalankan:
    python app_hf.py
    -> http://localhost:7860
"""

from __future__ import annotations

import os

# HF Spaces menyetel GRADIO_SSR_MODE=true; API JSON ini butuh CSR agar
# route FastAPI custom (terutama GET /) tidak ditimpa UI Gradio.
os.environ.setdefault("GRADIO_SSR_MODE", "false")

import json
import re
import shutil
import tempfile
import threading
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import (
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from gradio import Server
import spaces
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from pydantic import BaseModel
from sqlalchemy import text
from werkzeug.security import check_password_hash, generate_password_hash

from src.config import settings
from src.feedback_i18n import feedbacks_en
from src.pipeline import DEFAULT_MODEL_PATH, PipelineError, analyze_video
from src.report import JOINT_ANGLE_CSV, JOINT_ANGLE_PNG, find_angle_csv, find_angle_plot
from src.storage import (
    StorageError,
    SupabaseStorage,
    build_storage,
    job_key,
)

# Helper DB, schema, dan konstanta gerakan kini tinggal di src.db /
# src.movements.catalog — modul Flask UI tidak lagi diimpor di sini
# (menghindari side-effect Flask app + init ganda di HF).
from src.db import (
    Analysis,
    DB_PATH,
    User,
    chart_angle_series_from_data,
    count_user_analyses,
    create_user,
    get_session,
    get_user_by_id,
    get_user_by_username,
    get_user_password_hash,
    init_db,
    parse_angle_data,
    parse_metric_details,
    read_angle_series,
    score_label_en,
)
from src.movements.catalog import MOVEMENT_GROUP_OF, movement_label

ALLOWED_EXTENSIONS = {".mp4", ".mov"}
JOB_ID_RE = re.compile(r"^req_[0-9a-f]{12}$")
PROGRESS_JOB_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

# Mencegah 2 analisis berjalan bersamaan (MediaPipe & writer tidak thread-safe).
ANALYSIS_LOCK = threading.Lock()

# Alias lokal: call sites lama tidak berubah; DB path dibaca saat call
# agar monkeypatch app_hf.DB_PATH pada test tetap dihormati.
_MOVEMENT_GROUP_OF = MOVEMENT_GROUP_OF
_movement_label = movement_label
_parse_angle_data = parse_angle_data
_parse_metric_details = parse_metric_details
_read_angle_series = read_angle_series
_chart_angle_series_from_data = chart_angle_series_from_data
_score_label_en = score_label_en


def _get_hash(username: str) -> str:
    return get_user_password_hash(username, db_path=DB_PATH)


def _user_video_count(user_id) -> int:
    return count_user_analyses(user_id, db_path=DB_PATH)


init_db()

OUTPUT_DIR = settings.output_dir
MAX_FILE_SIZE_MB = settings.max_file_size_mb

API_TOKEN_MAX_AGE = int(os.environ.get("GYMCATCH_API_TOKEN_MAX_AGE", "604800"))
RESET_TOKEN_MAX_AGE = int(os.environ.get("GYMCATCH_RESET_TOKEN_MAX_AGE", "3600"))
DEFAULT_ALLOWED_ORIGINS = "https://*.pages.dev,http://localhost:5500"
PAGES_ORIGIN_REGEX = r"https://.*\.pages\.dev"


def _api_error(status_code: int, message: str, error_key: str) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={"error": message, "error_key": error_key},
    )


def _allowed_origins() -> list[str]:
    raw = os.environ.get("ALLOWED_ORIGINS", DEFAULT_ALLOWED_ORIGINS)
    return [
        origin.strip()
        for origin in raw.split(",")
        if origin.strip() and "*" not in origin
    ]


def _allowed_origin_regex() -> str:
    return os.environ.get("ALLOWED_ORIGIN_REGEX", PAGES_ORIGIN_REGEX)


token_serializer = URLSafeTimedSerializer(
    settings.secret_key or "gymcatch-dev-secret-prototype",
    salt="gymcatch-api-auth",
)
reset_serializer = URLSafeTimedSerializer(
    settings.secret_key or "gymcatch-dev-secret-prototype",
    salt="koribantes-password-reset",
)

bearer_scheme = HTTPBearer(auto_error=False)

_storage_instance = None
_storage_lock = threading.Lock()


def _storage():
    global _storage_instance
    if _storage_instance is None:
        with _storage_lock:
            if _storage_instance is None:
                _storage_instance = build_storage(settings)
    return _storage_instance


def _owns_job(job_id: str, user_id: int) -> bool:
    with get_session(db_path=DB_PATH) as session:
        row = session.execute(
            text(
                "SELECT 1 FROM analyses"
                " WHERE job_id = :job_id AND user_id = :user_id"
            ),
            {"job_id": job_id, "user_id": user_id},
        ).first()
    return row is not None


def _email_exists(email: str) -> bool:
    with get_session(db_path=DB_PATH) as session:
        row = session.execute(
            text("SELECT 1 FROM users WHERE LOWER(email) = :email"),
            {"email": email},
        ).first()
    return row is not None


def _profile_payload(user_id: int) -> dict:
    with get_session(db_path=DB_PATH) as session:
        row = session.execute(
            text(
                "SELECT username, email, first_name, last_name, job_title, full_name"
                " FROM users WHERE id = :user_id"
            ),
            {"user_id": user_id},
        ).mappings().first()
    if row is None:
        return {}
    return {
        "username": row["username"] or "",
        "email": row["email"] or "",
        "first_name": row["first_name"] or "",
        "last_name": row["last_name"] or "",
        "job_title": row["job_title"] or "",
        "full_name": row["full_name"] or "",
    }


def _media_url(job_id: str, filename: str, download_name: str | None = None) -> str:
    """URL file hasil: signed URL Supabase atau endpoint download lokal."""
    if isinstance(_storage(), SupabaseStorage):
        return _storage().get_presigned_url(
            job_key(job_id, filename),
            download_name=download_name,
        )
    return f"/api/download/{job_id}/{Path(filename).as_posix()}"


def _artifact_names(job_id: str) -> dict[str, str | None]:
    """Nama artefak hasil pipeline; fallback nama kanonik untuk Supabase."""
    folder = OUTPUT_DIR / job_id
    video_name = next(
        (f.name for f in sorted(folder.glob("squat_annotated.*"))), None
    )
    plot_path = find_angle_plot(folder)
    csv_path = find_angle_csv(folder)
    if folder.exists():
        return {
            "video": video_name,
            "plot": plot_path.name if plot_path else None,
            "csv": csv_path.name if csv_path else None,
        }
    return {
        "video": video_name or "squat_annotated.webm",
        "plot": plot_path.name if plot_path else JOINT_ANGLE_PNG,
        "csv": csv_path.name if csv_path else JOINT_ANGLE_CSV,
    }


def _sample_names(job_id: str) -> list[str]:
    folder = OUTPUT_DIR / job_id
    if folder.exists():
        return [f.name for f in sorted(folder.glob("sample_*.jpg"))]
    return ["sample_start.jpg", "sample_mid.jpg", "sample_end.jpg"]


def _timestamp_labels(raw: str) -> tuple[str, str]:
    bulan_id = (
        "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
        "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
    )
    bulan_en = (
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    )
    try:
        dt = datetime.fromisoformat(raw)
        label_id = dt.strftime(f"%d {bulan_id[dt.month - 1]} %Y, %H:%M")
        label_en = dt.strftime(f"%d {bulan_en[dt.month - 1]} %Y, %H:%M")
        return label_id, label_en
    except Exception:
        return raw, raw


def _angle_payload(row) -> tuple[dict | None, dict | None]:
    stored_angles = _parse_angle_data(row["angle_data"])
    folder = OUTPUT_DIR / row["job_id"]
    angle_data = (
        stored_angles
        if stored_angles is not None
        else _read_angle_series(folder)
    )
    return angle_data, _chart_angle_series_from_data(angle_data)


app = Server(
    title="GymCatch API",
    description="JSON API analisis gerakan olahraga GymCatch.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_origin_regex=_allowed_origin_regex(),
    allow_methods=["*"],
    allow_headers=["*"],
)


@spaces.GPU
def _gpu_placeholder():
    """Dummy function to satisfy HF ZeroGPU startup requirement. MediaPipe runs on CPU; GPU not used."""
    return "ok"


@app.exception_handler(HTTPException)
async def _http_exception_json(request, exc: HTTPException):
    detail = exc.detail
    payload = detail if isinstance(detail, dict) else {"error": str(detail)}
    return JSONResponse(
        status_code=exc.status_code,
        content=payload,
        headers=exc.headers,
    )


def _extract_app_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None,
) -> str | None:
    raw = request.headers.get("x-app-token")
    if raw:
        token = raw.strip()
        if token.lower().startswith("bearer "):
            token = token[7:].strip()
        return token or None
    if credentials is not None and credentials.scheme.lower() == "bearer":
        return credentials.credentials
    return None


def _current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> User:
    """Auth via X-App-Token (production) or Authorization bearer (backward compat)."""
    token = _extract_app_token(request, credentials)
    if not token:
        raise _api_error(
            401,
            "X-App-Token atau Authorization bearer token wajib diisi.",
            "auth_required",
        )
    try:
        payload = token_serializer.loads(
            token,
            max_age=API_TOKEN_MAX_AGE,
        )
    except SignatureExpired:
        raise _api_error(401, "Token kedaluwarsa.", "token_expired")
    except BadSignature:
        raise _api_error(401, "Token tidak valid.", "token_invalid")

    uid = payload.get("uid")
    username = payload.get("username")
    if not isinstance(uid, int):
        raise _api_error(401, "Token tidak valid.", "token_invalid")
    user = get_user_by_id(uid, db_path=DB_PATH)
    if user is None or user.username != username:
        raise _api_error(401, "User tidak ditemukan.", "user_not_found")
    return user


CurrentUser = Depends(_current_user)


@app.get("/")
def health():
    return {"status": "ok"}


class RegisterRequest(BaseModel):
    username: str
    password: str
    email: str


@app.post("/api/register")
def register(payload: RegisterRequest):
    username = payload.username.strip()
    email = payload.email.strip().lower()
    if not username or not payload.password or not email:
        raise _api_error(
            400,
            "Username, email, dan password wajib diisi.",
            "missing_fields",
        )
    if len(payload.password) < 4:
        raise _api_error(
            400,
            "Password minimal 4 karakter.",
            "password_short",
        )
    if _email_exists(email):
        raise _api_error(400, "Email sudah dipakai.", "email_taken")

    user = create_user(
        username,
        generate_password_hash(payload.password),
        email=email,
        db_path=DB_PATH,
    )
    if user is None:
        raise _api_error(400, "Username sudah dipakai.", "username_taken")
    return {"user_id": int(user.id), "username": user.username}


class LoginRequest(BaseModel):
    username: str
    password: str


class ProfileUpdateRequest(BaseModel):
    first_name: str = ""
    last_name: str = ""
    job_title: str = ""
    email: str = ""
    old_password: str = ""
    new_password: str = ""


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str
    confirm_password: str


@app.post("/api/login")
def login(payload: LoginRequest):
    username = payload.username.strip()
    user = get_user_by_username(username, db_path=DB_PATH) if username else None
    if user is None or not check_password_hash(_get_hash(username), payload.password):
        raise _api_error(
            401,
            "Username atau password salah.",
            "bad_credentials",
        )
    token = token_serializer.dumps(
        {"uid": int(user.id), "username": user.username}
    )
    return {
        "token": token,
        "user_id": int(user.id),
        "username": user.username,
    }


@app.post("/api/forgot-password")
def forgot_password(payload: ForgotPasswordRequest):
    email = payload.email.strip().lower()
    if not email:
        raise _api_error(400, "Email wajib diisi.", "missing_fields")

    with get_session(db_path=DB_PATH) as session:
        row = session.execute(
            text("SELECT id, username FROM users WHERE LOWER(email) = :email"),
            {"email": email},
        ).mappings().first()

    if row is None:
        raise _api_error(404, "Email tidak ditemukan.", "email_not_found")

    token = reset_serializer.dumps(
        {"uid": int(row["id"]), "email": email, "username": row["username"]}
    )
    return {"token": token, "username": row["username"], "email": email}


@app.post("/api/reset-password")
def reset_password(payload: ResetPasswordRequest):
    token = payload.token.strip()
    try:
        data = reset_serializer.loads(token, max_age=RESET_TOKEN_MAX_AGE)
    except SignatureExpired:
        raise _api_error(
            400,
            "Link reset sudah kedaluwarsa. Silakan minta link baru.",
            "reset_expired",
        )
    except BadSignature:
        raise _api_error(400, "Link reset tidak valid.", "reset_invalid")

    uid = data.get("uid") if isinstance(data, dict) else None
    if not isinstance(uid, int):
        raise _api_error(400, "Link reset tidak valid.", "reset_invalid")
    if len(payload.new_password) < 4:
        raise _api_error(
            400,
            "Password baru minimal 4 karakter.",
            "password_short",
        )
    if payload.new_password != payload.confirm_password:
        raise _api_error(
            400,
            "Konfirmasi password tidak cocok.",
            "password_mismatch",
        )

    with get_session(db_path=DB_PATH) as session:
        exists = session.execute(
            text("SELECT id FROM users WHERE id = :uid"), {"uid": uid}
        ).first()
        if exists is None:
            raise _api_error(400, "Link reset tidak valid.", "reset_invalid")
        session.execute(
            text("UPDATE users SET password_hash = :password_hash WHERE id = :uid"),
            {
                "password_hash": generate_password_hash(payload.new_password),
                "uid": uid,
            },
        )

    return {"status": "ok"}


@app.get("/api/me")
def me(user: User = CurrentUser):
    profile = _profile_payload(int(user.id))
    if not profile:
        raise _api_error(401, "User tidak ditemukan.", "user_not_found")
    return {
        "user_id": int(user.id),
        **profile,
        "videos_used": _user_video_count(int(user.id)),
        "videos_max": settings.max_videos_per_user,
    }


@app.post("/api/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = CurrentUser,
):
    first_name = payload.first_name.strip()
    last_name = payload.last_name.strip()
    job_title = payload.job_title.strip()
    email = payload.email.strip().lower()
    old_password = payload.old_password or ""
    new_password = payload.new_password or ""

    with get_session(db_path=DB_PATH) as session:
        row = session.execute(
            text("SELECT email, password_hash FROM users WHERE id = :user_id"),
            {"user_id": int(user.id)},
        ).mappings().first()
        if row is None:
            raise _api_error(401, "User tidak ditemukan.", "user_not_found")

        new_email = email if email else (row["email"] or "")
        if email and email != (row["email"] or ""):
            duplicate = session.execute(
                text(
                    "SELECT id FROM users"
                    " WHERE LOWER(email) = :email AND id != :user_id"
                ),
                {"email": email, "user_id": int(user.id)},
            ).first()
            if duplicate is not None:
                raise _api_error(400, "Email sudah dipakai.", "email_taken")

        if new_password:
            if not check_password_hash(row["password_hash"], old_password):
                raise _api_error(
                    400,
                    "Password lama salah.",
                    "bad_old_password",
                )
            if len(new_password) < 4:
                raise _api_error(
                    400,
                    "Password baru minimal 4 karakter.",
                    "password_short",
                )
            session.execute(
                text("UPDATE users SET password_hash = :password_hash WHERE id = :user_id"),
                {
                    "password_hash": generate_password_hash(new_password),
                    "user_id": int(user.id),
                },
            )

        full_name = f"{first_name} {last_name}".strip()
        session.execute(
            text(
                "UPDATE users SET first_name = :first_name, last_name = :last_name,"
                " job_title = :job_title, email = :email, full_name = :full_name"
                " WHERE id = :user_id"
            ),
            {
                "first_name": first_name,
                "last_name": last_name,
                "job_title": job_title,
                "email": new_email,
                "full_name": full_name,
                "user_id": int(user.id),
            },
        )

    profile = _profile_payload(int(user.id))
    return {
        "user_id": int(user.id),
        **profile,
        "videos_used": _user_video_count(int(user.id)),
        "videos_max": settings.max_videos_per_user,
    }


@app.post("/api/analyze")
def analyze(
    video: UploadFile = File(None),
    movement_type: str = Form("squat_standard"),
    job_id: str = Form(""),
    user: User = CurrentUser,
):
    if not PROGRESS_JOB_ID_RE.match(job_id):
        job_id = uuid.uuid4().hex[:12]
    movement_type = (movement_type or "squat_standard").strip().lower()
    if movement_type not in _MOVEMENT_GROUP_OF:
        raise _api_error(400, "Gerakan tidak dikenal.", "bad_movement")

    videos_max = settings.max_videos_per_user
    if videos_max > 0:
        videos_used = _user_video_count(int(user.id))
        if videos_used >= videos_max:
            raise _api_error(
                429,
                (
                    f"Kuota video tercapai ({videos_used}/{videos_max}). "
                    "Hapus video lama untuk mengunggah lagi."
                ),
                "quota_exceeded",
            )

    if video is None or not video.filename:
        raise _api_error(
            400,
            "Tidak ada file video yang diunggah.",
            "no_video",
        )
    suffix = Path(video.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise _api_error(
            400,
            "Format tidak didukung. Gunakan mp4 atau mov.",
            "bad_format",
        )

    data = video.file.read()
    size_mb = len(data) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise _api_error(
            400,
            (
                f"Ukuran file {size_mb:.1f} MB melebihi batas "
                f"{MAX_FILE_SIZE_MB} MB."
            ),
            "too_large",
        )

    tmp_path: Path | None = None
    out_dir = OUTPUT_DIR / f"req_{uuid.uuid4().hex[:12]}"
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(data)
            tmp_path = Path(tmp.name)

        with ANALYSIS_LOCK:
            result = analyze_video(
                video_path=tmp_path,
                model_path=DEFAULT_MODEL_PATH,
                output_dir=str(out_dir),
                movement_type=movement_type,
            )
    except PipelineError as exc:
        shutil.rmtree(out_dir, ignore_errors=True)
        raise _api_error(
            422,
            f"Gagal menganalisis video: {exc}",
            "pipeline_error",
        )
    except Exception as exc:  # noqa: BLE001
        shutil.rmtree(out_dir, ignore_errors=True)
        raise _api_error(
            500,
            f"Terjadi kesalahan tak terduga: {exc}",
            "server_error",
        )
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass

    job_dir = result.annotated_video_path.parent
    job_id = job_dir.name
    try:
        _storage().save_job(job_dir, job_id)
    except (StorageError, OSError) as exc:
        shutil.rmtree(out_dir, ignore_errors=True)
        raise _api_error(
            500,
            f"Gagal menyimpan hasil analisis: {exc}",
            "storage_error",
        )

    left = result.left_analysis
    right = result.right_analysis
    if result.display_mode == "both":
        primary = left if left.rep_count >= right.rep_count else right
    elif result.display_mode == "left":
        primary = left
    elif result.display_mode == "right":
        primary = right
    else:
        primary = left

    if result.score_side in ("kiri", "kanan"):
        primary = left if result.score_side == "kiri" else right

    reps_value = (
        0 if result.metric_kind in ("hold", "sequence") else primary.rep_count
    )

    samples = [
        _media_url(job_id, path.name)
        for path in result.sample_frames
        if path is not None and Path(path).exists()
    ]
    plot_name = (
        result.plot_path.name
        if result.plot_path is not None and Path(result.plot_path).exists()
        else None
    )
    video_name = result.annotated_video_path.name
    video_url = _media_url(job_id, video_name)
    plot_url = _media_url(job_id, plot_name) if plot_name else None
    angle_payload = {
        "mode": result.display_mode,
        "left": list(result.left_angles),
        "right": list(result.right_angles),
    }

    try:
        with ANALYSIS_LOCK:
            with get_session(db_path=DB_PATH) as session:
                session.add(
                    Analysis(
                        job_id=job_id,
                        timestamp=datetime.now().isoformat(timespec="seconds"),
                        video_name=video.filename,
                        score=(
                            round(result.score, 1)
                            if result.score is not None
                            else None
                        ),
                        score_label=result.score_label,
                        reps=reps_value,
                        rom=(
                            round(primary.rom, 1)
                            if primary.rom is not None
                            else None
                        ),
                        stability=round(result.stability),
                        consistency=(
                            round(primary.consistency, 3)
                            if primary.consistency is not None
                            else None
                        ),
                        feedbacks=json.dumps(
                            list(result.feedback_list), ensure_ascii=False
                        ),
                        folder_path=f"output/{job_id}",
                        user_id=int(user.id),
                        movement_type=result.movement_type,
                        duration_sec=round(result.duration_sec, 1),
                        exercise_type=result.exercise_type,
                        movement_control=(
                            round(result.movement_control, 1)
                            if result.movement_control is not None
                            else None
                        ),
                        metric_kind=result.metric_kind,
                        metric_details=(
                            json.dumps(result.metric_details, ensure_ascii=False)
                            if result.metric_details is not None
                            else None
                        ),
                        angle_data=json.dumps(angle_payload, ensure_ascii=False),
                    )
                )
    except Exception as exc:  # noqa: BLE001 — history gagal tidak membatalkan analisis
        print(f"[WARN] Gagal menyimpan history: {exc}")

    return {
        "job_id": job_id,
        "score": round(result.score, 1) if result.score is not None else None,
        "score_label": result.score_label,
        "reps": reps_value,
        "metric_kind": result.metric_kind,
        "metric_details": result.metric_details,
        "rom": round(primary.rom, 1) if primary.rom is not None else None,
        "stability": round(result.stability),
        "consistency": (
            round(primary.consistency, 3)
            if primary.consistency is not None
            else None
        ),
        "duration_sec": round(result.duration_sec, 1),
        "movement_control": (
            round(result.movement_control, 1)
            if result.movement_control is not None
            else None
        ),
        "movement_control_details": result.movement_control_details,
        "side": primary.side,
        "movement_type": result.movement_type,
        "exercise_type": result.exercise_type,
        "feedbacks": list(result.feedback_list),
        "process_sec": round(result.process_sec, 2),
        "samples": samples,
        "plot_url": plot_url,
        "video_url": video_url,
        "is_browser_playable": video_name.lower().endswith(".webm"),
        "angle_data": angle_payload,
    }


@app.get("/api/history")
def history(user: User = CurrentUser):
    with get_session(db_path=DB_PATH) as session:
        rows = session.execute(
            text(
                "SELECT id, job_id, timestamp, video_name, score, score_label, reps,"
                " rom, consistency, stability, folder_path, movement_type,"
                " duration_sec, exercise_type, metric_kind, metric_details,"
                " angle_data"
                " FROM analyses WHERE user_id = :user_id"
                " ORDER BY timestamp DESC, id DESC LIMIT 50"
            ),
            {"user_id": int(user.id)},
        ).mappings().all()

    data = []
    for row in rows:
        angle_data, angle_series = _angle_payload(row)
        timestamp_label, timestamp_label_en = _timestamp_labels(row["timestamp"])
        artifacts = _artifact_names(row["job_id"])
        data.append(
            {
                "id": row["id"],
                "job_id": row["job_id"],
                "timestamp": row["timestamp"],
                "timestamp_label": timestamp_label,
                "timestamp_label_en": timestamp_label_en,
                "original_name": row["video_name"],
                "score": row["score"],
                "score_label": row["score_label"],
                "score_label_en": _score_label_en(row["score_label"]),
                "reps": row["reps"],
                "rom": row["rom"],
                "stability": row["stability"],
                "consistency": row["consistency"],
                "movement_type": row["movement_type"],
                "movement_label": _movement_label(row["movement_type"]),
                "duration_sec": row["duration_sec"],
                "exercise_type": row["exercise_type"],
                "metric_kind": row["metric_kind"],
                "metric": _parse_metric_details(row["metric_details"]),
                "angle_data": angle_data,
                "angle_series": angle_series,
                "files": artifacts,
            }
        )
    return {"items": data, "count": len(data)}


class RenameAnalysisRequest(BaseModel):
    video_name: str


@app.post("/api/rename/{job_id}")
def rename_analysis(
    job_id: str,
    payload: RenameAnalysisRequest,
    user: User = CurrentUser,
):
    if not JOB_ID_RE.match(job_id):
        raise _api_error(404, "Riwayat tidak ditemukan.", "not_found")
    if not _owns_job(job_id, int(user.id)):
        raise _api_error(404, "Riwayat tidak ditemukan.", "not_found")

    new_name = payload.video_name.strip()[:200]
    if not new_name:
        raise _api_error(400, "Nama file wajib diisi.", "missing_fields")

    with get_session(db_path=DB_PATH) as session:
        session.execute(
            text(
                "UPDATE analyses SET video_name = :video_name"
                " WHERE job_id = :job_id AND user_id = :user_id"
            ),
            {"video_name": new_name, "job_id": job_id, "user_id": int(user.id)},
        )

    return {"job_id": job_id, "original_name": new_name}


@app.get("/api/result/{job_id}")
def result_detail(job_id: str, user: User = CurrentUser):
    if not JOB_ID_RE.match(job_id):
        raise _api_error(404, "Riwayat tidak ditemukan.", "not_found")
    if not _owns_job(job_id, int(user.id)):
        raise _api_error(404, "Riwayat tidak ditemukan.", "not_found")

    with get_session(db_path=DB_PATH) as session:
        row = session.execute(
            text("SELECT * FROM analyses WHERE job_id = :job_id AND user_id = :user_id"),
            {"job_id": job_id, "user_id": int(user.id)},
        ).mappings().first()
    if row is None:
        raise _api_error(404, "Riwayat tidak ditemukan.", "not_found")

    try:
        feedbacks = json.loads(row["feedbacks"]) if row["feedbacks"] else []
    except (ValueError, TypeError):
        feedbacks = []

    artifacts = _artifact_names(job_id)
    video_name = artifacts["video"]
    plot_name = artifacts["plot"]
    csv_name = artifacts["csv"]
    angle_data, angle_series = _angle_payload(row)
    timestamp_label, timestamp_label_en = _timestamp_labels(row["timestamp"])

    return {
        "job_id": row["job_id"],
        "timestamp": row["timestamp"],
        "timestamp_label": timestamp_label,
        "timestamp_label_en": timestamp_label_en,
        "original_name": row["video_name"],
        "score": row["score"],
        "score_label": row["score_label"],
        "score_label_en": _score_label_en(row["score_label"]),
        "reps": row["reps"],
        "rom": row["rom"],
        "stability": row["stability"],
        "consistency": row["consistency"],
        "movement_type": row["movement_type"],
        "movement_label": _movement_label(row["movement_type"]),
        "duration_sec": row["duration_sec"],
        "exercise_type": row["exercise_type"],
        "metric_kind": row["metric_kind"],
        "metric": _parse_metric_details(row["metric_details"]),
        "movement_control": row["movement_control"],
        "feedbacks": feedbacks,
        "feedbacks_en": feedbacks_en(feedbacks),
        "files": artifacts,
        "samples": _sample_names(job_id),
        "video_url": _media_url(job_id, video_name) if video_name else None,
        "plot_url": _media_url(job_id, plot_name) if plot_name else None,
        "csv_url": (
            _media_url(job_id, csv_name, download_name=csv_name)
            if csv_name
            else None
        ),
        "angle_data": angle_data,
        "angle_series": angle_series,
        "is_browser_playable": bool(
            video_name and video_name.lower().endswith(".webm")
        ),
    }


@app.get("/api/download/{job_id}/{file_path:path}")
def download_file(job_id: str, file_path: str, user: User = CurrentUser):
    if not JOB_ID_RE.match(job_id):
        raise _api_error(404, "File tidak ditemukan.", "not_found")
    if not _owns_job(job_id, int(user.id)):
        raise _api_error(404, "File tidak ditemukan.", "not_found")

    relative = Path(file_path.strip("/"))
    if not relative.name or ".." in relative.parts or relative.is_absolute():
        raise _api_error(404, "File tidak ditemukan.", "not_found")
    filename = relative.as_posix()

    if isinstance(_storage(), SupabaseStorage):
        try:
            url = _storage().get_presigned_url(
                job_key(job_id, filename),
                download_name=relative.name,
            )
        except StorageError as exc:
            raise _api_error(
                500,
                f"Gagal membuat signed URL: {exc}",
                "storage_error",
            )
        return RedirectResponse(url, status_code=302)

    target = (OUTPUT_DIR / job_id / relative).resolve()
    job_root = (OUTPUT_DIR / job_id).resolve()
    if job_root not in target.parents or not target.is_file():
        raise _api_error(404, "File tidak ditemukan.", "not_found")
    return FileResponse(target, filename=relative.name, as_attachment=True)


@app.post("/api/delete/{job_id}")
def delete_analysis(job_id: str, user: User = CurrentUser):
    if not JOB_ID_RE.match(job_id):
        raise _api_error(404, "Riwayat tidak ditemukan.", "not_found")
    if not _owns_job(job_id, int(user.id)):
        raise _api_error(404, "Riwayat tidak ditemukan.", "not_found")

    try:
        _storage().delete_prefix(job_key(job_id))
    except (StorageError, OSError) as exc:
        raise _api_error(
            500,
            f"Gagal menghapus artefak analisis: {exc}",
            "storage_error",
        )

    with get_session(db_path=DB_PATH) as session:
        session.execute(
            text("DELETE FROM analyses WHERE job_id = :job_id AND user_id = :user_id"),
            {"job_id": job_id, "user_id": int(user.id)},
        )

    shutil.rmtree(OUTPUT_DIR / job_id, ignore_errors=True)
    return Response(status_code=204)


demo = app  # Gradio launcher convention (HF reads this)


if __name__ == "__main__":
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        show_error=True,
        ssr_mode=False,
    )
