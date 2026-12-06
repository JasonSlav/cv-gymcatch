"""
Backend Flask untuk CV Koribantes (arsitektur client-server).

Route:
- GET  /                    → render templates/index.html
- POST /analyze             → terima video, jalankan src.pipeline.analyze_video,
                              balik JSON (skor, metrik, feedback, sampel frame)
- GET  /history             → daftar riwayat analisis (SQLite)
- GET  /result/<job_id>     → detail satu riwayat
- GET  /download/<job_id>/<file> → unduh file dari output/<job_id>/
- POST /delete/<job_id>     → hapus riwayat + folder hasil
- POST /rename/<job_id>     → ubah nama tampilan riwayat
- GET  /output/<filename>   → sajikan file hasil analisis dari folder output/

Logika AI tetap di src/ (tidak disentuh). app.py (Streamlit) dibiarkan
sebagai cadangan.

Jalankan:
    python app_flask.py
    → http://localhost:5000  (atau http://<ip-laptop>:5000 dari perangkat lain)
"""

from __future__ import annotations

import csv
import json
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import uuid
from datetime import datetime
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from src.config import settings
from src.feedback_i18n import feedback_en, feedbacks_en
from src.movements import get_movement_config
from src.pipeline import DEFAULT_MODEL_PATH, PipelineError, analyze_video
from src.report import find_angle_csv, find_angle_plot
from src.storage import (
    LocalStorage,
    StorageError,
    SupabaseStorage,
    build_storage,
    job_key,
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = settings.output_dir
DB_PATH = Path(os.environ.get("GYMCATCH_DB_PATH", str(BASE_DIR / "history.db")))
MAX_FILE_SIZE_MB = settings.max_file_size_mb
ALLOWED_EXTENSIONS = {".mp4", ".mov"}
JOB_ID_RE = re.compile(r"^req_[0-9a-f]{12}$")

# Mencegah 2 analisis berjalan bersamaan (MediaPipe & writer tidak thread-safe).
ANALYSIS_LOCK = threading.Lock()

# Progres analisis per job_id (diisi callback pipeline, dibaca GET /progress).
PROGRESS_DICT: dict = {}
progress_lock = threading.Lock()

PROGRESS_JOB_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

app = Flask(__name__)
# Prototype: fallback dev key. Produksi wajib pakai env SECRET_KEY.
app.secret_key = os.environ.get("SECRET_KEY", "gymcatch-dev-secret-prototype")
csrf = CSRFProtect(app)

RESET_TOKEN_MAX_AGE = 3600
reset_serializer = URLSafeTimedSerializer(
    app.secret_key, salt="koribantes-password-reset"
)

login_manager = LoginManager()
login_manager.login_view = "login"
# Pesan dwibahasa saat pengguna anonim menembak halaman ber-login
# (dict dibaca base.html sebagai {id, en}).
login_manager.login_message = {
    "id": "Masuk untuk mengakses halaman ini.",
    "en": "Please log in to access this page.",
}
login_manager.login_message_category = "error"
login_manager.init_app(app)


@app.after_request
def no_cache_html(response):
    """HTML selalu revalidasi — cegah halaman lama dari cache heuristic browser."""
    if response.content_type.startswith("text/html"):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    """CSRF gagal: JSON untuk /analyze, teks 400 untuk form HTML."""
    if request.path.startswith("/analyze"):
        return jsonify(
            {
                "error": "Sesi formulir kedaluwarsa. Muat ulang halaman.",
                "error_key": "csrf",
            }
        ), 400
    return (
        "Sesi formulir kedaluwarsa. Muat ulang halaman lalu coba lagi.",
        400,
    )


class User(UserMixin):
    """User Flask-Login yang dibaca dari tabel users (SQLite)."""

    def __init__(self, id_: int, username: str):
        self.id = str(id_)
        self.username = username

    @staticmethod
    def get(user_id: int) -> "User | None":
        conn = sqlite3.connect(DB_PATH)
        try:
            row = conn.execute(
                "SELECT id, username FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return User(row[0], row[1])

    @staticmethod
    def find_by_username(username: str) -> "User | None":
        conn = sqlite3.connect(DB_PATH)
        try:
            row = conn.execute(
                "SELECT id, username FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        return User(row[0], row[1])

    @staticmethod
    def create(username: str, password_hash: str, email: str = "") -> "User | None":
        conn = sqlite3.connect(DB_PATH)
        try:
            cur = conn.execute(
                "INSERT INTO users (username, password_hash, email) VALUES (?, ?, ?)",
                (username, password_hash, email),
            )
            conn.commit()
            return User(cur.lastrowid, username)
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()


@login_manager.user_loader
def load_user(user_id: str):
    try:
        return User.get(int(user_id))
    except (TypeError, ValueError):
        return None


def _to_output_url(path) -> str:
    """URL publik untuk file di dalam OUTPUT_DIR (mendukung subfolder UUID)."""
    return "/output/" + Path(path).relative_to(OUTPUT_DIR).as_posix()


_storage_instance = None
_storage_lock = threading.Lock()


def _storage():
    if app.config.get("TESTING"):
        return LocalStorage(OUTPUT_DIR)
    global _storage_instance
    if _storage_instance is None:
        with _storage_lock:
            if _storage_instance is None:
                _storage_instance = build_storage(settings)
    return _storage_instance


def _user_video_count(user_id=None) -> int:
    if user_id is None:
        if not current_user.is_authenticated:
            return 0
        user_id = current_user.get_id()
    conn = sqlite3.connect(DB_PATH)
    try:
        row = conn.execute(
            "SELECT COUNT(*) FROM analyses WHERE user_id = ?", (user_id,)
        ).fetchone()
    finally:
        conn.close()
    return int(row[0]) if row else 0


def init_db(db_path=None) -> None:
    """Buat/migrasi tabel (idempotent) — users + analyses(user_id)."""
    conn = sqlite3.connect(db_path or DB_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY,
                job_id TEXT NOT NULL UNIQUE,
                timestamp TEXT NOT NULL,
                video_name TEXT NOT NULL,
                score REAL,
                score_label TEXT,
                reps INTEGER,
                rom REAL,
                stability REAL,
                consistency REAL,
                feedbacks TEXT,
                folder_path TEXT NOT NULL,
                user_id INTEGER,
                movement_type TEXT DEFAULT 'squat',
                duration_sec REAL,
                exercise_type TEXT DEFAULT 'dynamic',
                movement_control REAL,
                metric_kind TEXT,
                metric_details TEXT,
                angle_data TEXT
            )
            """
        )
        # Migrasi DB lama: tambah kolom bila belum ada.
        cols = {r[1] for r in conn.execute("PRAGMA table_info(analyses)").fetchall()}
        if "user_id" not in cols:
            conn.execute("ALTER TABLE analyses ADD COLUMN user_id INTEGER")
            # Baris tanpa user (demo/legacy) dihapus agar riwayat bersifat privat.
            conn.execute("DELETE FROM analyses WHERE user_id IS NULL")
        if "movement_type" not in cols:
            conn.execute(
                "ALTER TABLE analyses ADD COLUMN movement_type TEXT DEFAULT 'squat'"
            )
        if "duration_sec" not in cols:
            conn.execute(
                "ALTER TABLE analyses ADD COLUMN duration_sec REAL"
            )
        if "exercise_type" not in cols:
            conn.execute(
                "ALTER TABLE analyses ADD COLUMN exercise_type TEXT"
                " DEFAULT 'dynamic'"
            )
        if "movement_control" not in cols:
            conn.execute(
                "ALTER TABLE analyses ADD COLUMN movement_control REAL"
            )
        if "metric_kind" not in cols:
            conn.execute("ALTER TABLE analyses ADD COLUMN metric_kind TEXT")
        if "metric_details" not in cols:
            conn.execute(
                "ALTER TABLE analyses ADD COLUMN metric_details TEXT"
            )
        if "angle_data" not in cols:
            conn.execute("ALTER TABLE analyses ADD COLUMN angle_data TEXT")
        # Migrasi profil: kolom full_name & email (default string kosong).
        user_cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "full_name" not in user_cols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN full_name TEXT NOT NULL DEFAULT ''"
            )
        if "email" not in user_cols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN email TEXT NOT NULL DEFAULT ''"
            )
        # Migrasi profil Gemini: first_name, last_name, job_title.
        # full_name tetap dipertahankan (sinkron = first + last).
        user_cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "first_name" not in user_cols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN first_name TEXT NOT NULL DEFAULT ''"
            )
        if "last_name" not in user_cols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN last_name TEXT NOT NULL DEFAULT ''"
            )
        if "job_title" not in user_cols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN job_title TEXT NOT NULL DEFAULT ''"
            )
        user_cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        if {"first_name", "full_name"} <= user_cols:
            conn.execute(
                "UPDATE users SET first_name = full_name"
                " WHERE (first_name IS NULL OR first_name = '')"
                " AND full_name IS NOT NULL AND full_name != ''"
            )
        conn.commit()
    finally:
        conn.close()


init_db()


@app.context_processor
def inject_movement_labels_en():
    return {"movement_labels_en": _MOVEMENT_LABELS_EN}


@app.context_processor
def inject_video_quota():
    used = _user_video_count() if current_user.is_authenticated else 0
    return {
        "videos_used": used,
        "videos_max": settings.max_videos_per_user,
    }


@app.route("/")
def index():
    return render_template("home.html", movement_groups=_build_movement_groups_ui())


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    error_key = None
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        user = User.find_by_username(username) if username else None
        if user is None or not check_password_hash(
            _get_hash(username), password
        ):
            error = "Username atau password salah."
            error_key = "bad_credentials"
        else:
            login_user(user)
            return redirect(url_for("index"))
    return render_template("login.html", error=error, error_key=error_key)


def _get_hash(username: str) -> str:
    conn = sqlite3.connect(DB_PATH)
    try:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
    finally:
        conn.close()
    return row[0] if row else ""


@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    error_key = None
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        email = (request.form.get("email") or "").strip().lower()
        if not username or not password or not email:
            error = "Username, email, dan password wajib diisi."
            error_key = "missing_fields"
        elif len(password) < 4:
            error = "Password minimal 4 karakter."
            error_key = "password_short"
        else:
            conn = sqlite3.connect(DB_PATH)
            try:
                duplicate_email = conn.execute(
                    "SELECT id FROM users WHERE LOWER(email) = ?", (email,)
                ).fetchone()
            finally:
                conn.close()
            if duplicate_email:
                error = "Email sudah dipakai."
                error_key = "email_taken"
            else:
                user = User.create(
                    username, generate_password_hash(password), email=email
                )
                if user is None:
                    error = "Username sudah dipakai."
                    error_key = "username_taken"
                else:
                    login_user(user)
                    return redirect(url_for("index"))
    return render_template("register.html", error=error, error_key=error_key)


@app.route("/logout", methods=["POST"])
def logout():
    logout_user()
    return redirect(url_for("index"))


def _flash(key_id: str, key_en: str, category: str = "success") -> None:
    """Pesan flash dwibahasa: template memilih sesuai bahasa aktif."""
    flash({"id": key_id, "en": key_en}, category)


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        if not email:
            _flash("Email wajib diisi.", "Email is required.", "error")
            return redirect(url_for("forgot_password"))

        conn = sqlite3.connect(DB_PATH)
        try:
            row = conn.execute(
                "SELECT id, username FROM users WHERE LOWER(email) = ?",
                (email,),
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            _flash("Email tidak ditemukan.", "Email not found.", "error")
            return redirect(url_for("forgot_password"))

        token = reset_serializer.dumps(
            {"uid": row[0], "email": email, "username": row[1]}
        )
        return render_template(
            "reset_password.html", token=token, email=email, username=row[1]
        )

    return render_template("forgot_password.html")


@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if request.method == "GET":
        return redirect(url_for("forgot_password"))

    token = request.form.get("token") or ""
    new_password = request.form.get("new_password") or ""
    confirm_password = request.form.get("confirm_password") or ""

    try:
        payload = reset_serializer.loads(token, max_age=RESET_TOKEN_MAX_AGE)
    except SignatureExpired:
        _flash(
            "Link reset sudah kedaluwarsa. Silakan minta link baru.",
            "The reset link has expired. Please request a new one.",
            "error",
        )
        return redirect(url_for("forgot_password"))
    except BadSignature:
        _flash(
            "Link reset tidak valid.",
            "The reset link is invalid.",
            "error",
        )
        return redirect(url_for("forgot_password"))

    uid = payload.get("uid") if isinstance(payload, dict) else None
    if not uid:
        _flash("Link reset tidak valid.", "The reset link is invalid.", "error")
        return redirect(url_for("forgot_password"))

    if len(new_password) < 4:
        _flash(
            "Password baru minimal 4 karakter.",
            "New password must be at least 4 characters.",
            "error",
        )
        return render_template(
            "reset_password.html",
            token=token,
            email=payload.get("email", ""),
            username=payload.get("username", ""),
        )
    if new_password != confirm_password:
        _flash(
            "Konfirmasi password tidak cocok.",
            "Password confirmation does not match.",
            "error",
        )
        return render_template(
            "reset_password.html",
            token=token,
            email=payload.get("email", ""),
            username=payload.get("username", ""),
        )

    conn = sqlite3.connect(DB_PATH)
    try:
        exists = conn.execute(
            "SELECT id FROM users WHERE id = ?", (uid,)
        ).fetchone()
        if exists is None:
            _flash("Link reset tidak valid.", "The reset link is invalid.", "error")
            return redirect(url_for("forgot_password"))
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (generate_password_hash(new_password), uid),
        )
        conn.commit()
    finally:
        conn.close()

    _flash(
        "Password berhasil direset. Silakan masuk.",
        "Password reset successfully. Please sign in.",
    )
    return redirect(url_for("login"))


@app.route("/profile")
@login_required
def profile():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        user = conn.execute(
            "SELECT username, full_name, email, first_name, last_name,"
            " job_title FROM users WHERE id = ?",
            (int(current_user.id),),
        ).fetchone()
    finally:
        conn.close()
    if user is None:
        logout_user()
        return redirect(url_for("index"))
    return render_template("profile.html", user=user)


@app.route("/profile/update", methods=["POST"])
@login_required
def profile_update():
    first_name = (request.form.get("first_name") or "").strip()
    last_name = (request.form.get("last_name") or "").strip()
    job_title = (request.form.get("job_title") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    old_password = request.form.get("old_password") or ""
    new_password = request.form.get("new_password") or ""

    conn = sqlite3.connect(DB_PATH)
    try:
        row = conn.execute(
            "SELECT username, email, password_hash FROM users WHERE id = ?",
            (int(current_user.id),),
        ).fetchone()
        if row is None:
            logout_user()
            conn.close()
            return redirect(url_for("index"))

        # Email opsional: hanya divalidasi/diubah bila diisi dan berbeda.
        new_email = email if email else (row[1] or "")
        if email and email != (row[1] or ""):
            duplicate_email = conn.execute(
                "SELECT id FROM users WHERE LOWER(email) = ? AND id != ?",
                (email, int(current_user.id)),
            ).fetchone()
            if duplicate_email:
                _flash("Email sudah dipakai.", "Email is already taken.", "error")
                return redirect(url_for("profile"))

        # Password opsional: wajib verifikasi password lama bila diganti.
        if new_password:
            if not check_password_hash(row[2], old_password):
                _flash(
                    "Password lama salah.",
                    "Current password is incorrect.",
                    "error",
                )
                return redirect(url_for("profile"))
            if len(new_password) < 4:
                _flash(
                    "Password baru minimal 4 karakter.",
                    "New password must be at least 4 characters.",
                    "error",
                )
                return redirect(url_for("profile"))
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (generate_password_hash(new_password), int(current_user.id)),
            )

        # full_name tetap sinkron (first + last) untuk kompatibilitas lama.
        full_name = f"{first_name} {last_name}".strip()
        conn.execute(
            "UPDATE users SET first_name = ?, last_name = ?, job_title = ?,"
            " email = ?, full_name = ? WHERE id = ?",
            (
                first_name,
                last_name,
                job_title,
                new_email,
                full_name,
                int(current_user.id),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    _flash("Profil berhasil diperbarui.", "Profile updated successfully.")
    return redirect(url_for("profile"))


@app.route("/analyze", methods=["POST"])
@login_required
def analyze():
    # job_id dari frontend (FormData); bila tidak valid/absen, server
    # menghasilkan sendiri — dipakai sebagai key progress polling.
    job_id = request.form.get("job_id") or ""
    if not PROGRESS_JOB_ID_RE.match(job_id):
        job_id = uuid.uuid4().hex[:12]

    # Jenis gerakan dipilih user via Card Selection UI (kartu di halaman awal).
    movement_type = (
        request.form.get("movement_type") or "squat_standard"
    ).strip().lower()

    # Gerakan/placeholder tak dikenal ditolak lebih awal (bukan 422 pipeline).
    if movement_type not in _MOVEMENT_GROUP_OF:
        return jsonify(
            {"error": "Gerakan tidak dikenal.", "error_key": "bad_movement"}
        ), 400

    videos_max = settings.max_videos_per_user
    if videos_max > 0:
        videos_used = _user_video_count()
        if videos_used >= videos_max:
            return jsonify(
                {
                    "error": (
                        f"Kuota video tercapai ({videos_used}/{videos_max}). "
                        "Hapus video lama untuk mengunggah lagi."
                    ),
                    "error_key": "quota_exceeded",
                }
            ), 429

    def on_progress(done: int, total: int) -> None:
        with progress_lock:
            PROGRESS_DICT[job_id] = (done, total)

    file = request.files.get("video")
    if file is None or not file.filename:
        return jsonify(
            {"error": "Tidak ada file video yang diunggah.", "error_key": "no_video"}
        ), 400

    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        return (
            jsonify(
                {
                    "error": "Format tidak didukung. Gunakan mp4 atau mov.",
                    "error_key": "bad_format",
                }
            ),
            400,
        )

    data = file.read()
    size_mb = len(data) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        return (
            jsonify(
                {
                    "error": (
                        f"Ukuran file {size_mb:.1f} MB melebihi batas "
                        f"{MAX_FILE_SIZE_MB} MB."
                    ),
                    "error_key": "too_large",
                }
            ),
            400,
        )

    tmp_path: Path | None = None
    # Folder unik per request → file antar-device tidak saling menimpa.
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
                progress_callback=on_progress,
            )
    except PipelineError as e:
        return jsonify(
            {"error": f"Gagal menganalisis video: {e}", "error_key": "pipeline_error"}
        ), 422
    except Exception as e:  # noqa: BLE001
        return jsonify(
            {"error": f"Terjadi kesalahan tak terduga: {e}", "error_key": "server_error"}
        ), 500
    finally:
        with progress_lock:
            PROGRESS_DICT.pop(job_id, None)
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass

    job_dir = result.annotated_video_path.parent
    job_id = job_dir.name
    try:
        _storage().save_job(job_dir, job_id)
    except (StorageError, OSError) as e:
        shutil.rmtree(out_dir, ignore_errors=True)
        return jsonify(
            {
                "error": f"Gagal menyimpan hasil analisis: {e}",
                "error_key": "storage_error",
            }
        ), 500

    # Pemilihan sisi — kaidah identik dengan app.py (Streamlit).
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

    # Metrik non-repetisi memakai sisi pembatas sebagai basis skor
    # (Bird Dog: pairs = min(L, R)).
    if result.score_side in ("kiri", "kanan"):
        primary = left if result.score_side == "kiri" else right

    # Hold/sequence tidak memakai kolom reps sebagai sumber kebenaran.
    reps_value = (
        0 if result.metric_kind in ("hold", "sequence") else primary.rep_count
    )

    samples = [
        _to_output_url(p)
        for p in result.sample_frames
        if p is not None and Path(p).exists()
    ]
    plot = None
    if result.plot_path is not None and Path(result.plot_path).exists():
        plot = _to_output_url(result.plot_path)

    # Video hasil: WebM/VP8 bisa diputar browser langsung; mp4v hanya
    # sebagai fallback codec (browser umumnya tidak mendukung).
    video_url = _to_output_url(result.annotated_video_path)
    is_browser_playable = result.annotated_video_path.suffix.lower() == ".webm"
    angle_payload = {
        "mode": result.display_mode,
        "left": list(result.left_angles),
        "right": list(result.right_angles),
    }

    # Simpan metadata ke history (SQLite). Kegagalan DB tidak boleh
    # membatalkan hasil analisis.
    try:
        with ANALYSIS_LOCK:
            conn = sqlite3.connect(DB_PATH)
            try:
                conn.execute(
                    "INSERT INTO analyses (job_id, timestamp, video_name, score,"
                    " score_label, reps, rom, stability, consistency, feedbacks,"
                    " folder_path, user_id, movement_type, duration_sec,"
                    " exercise_type, movement_control, metric_kind,"
                    " metric_details, angle_data)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        job_id,
                        datetime.now().isoformat(timespec="seconds"),
                        file.filename,
                        (
                            round(result.score, 1)
                            if result.score is not None
                            else None
                        ),
                        result.score_label,
                        reps_value,
                        round(primary.rom, 1) if primary.rom is not None else None,
                        round(result.stability),
                        (
                            round(primary.consistency, 3)
                            if primary.consistency is not None
                            else None
                        ),
                        json.dumps(list(result.feedback_list), ensure_ascii=False),
                        f"output/{job_id}",
                        current_user.get_id() and int(current_user.get_id()),
                        result.movement_type,
                        round(result.duration_sec, 1),
                        result.exercise_type,
                        (
                            round(result.movement_control, 1)
                            if result.movement_control is not None
                            else None
                        ),
                        result.metric_kind,
                        (
                            json.dumps(result.metric_details, ensure_ascii=False)
                            if result.metric_details is not None
                            else None
                        ),
                        json.dumps(angle_payload, ensure_ascii=False),
                    ),
                )
                conn.commit()
            finally:
                conn.close()
    except Exception as e:  # noqa: BLE001 — history gagal tidak membatalkan analisis
        print(f"[WARN] Gagal menyimpan history: {e}")

    return jsonify(
        {
            "job_id": job_id,
            "score": (
                round(result.score, 1) if result.score is not None else None
            ),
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
            "plot": plot,
            "video_url": video_url,
            "is_browser_playable": is_browser_playable,
            # Deret sudut untuk grafik interaktif (Chart.js).
            # None di list otomatis menjadi null oleh jsonify.
            "angle_data": angle_payload,
        }
    )


@app.route("/progress/<job_id>")
@login_required
def progress(job_id: str):
    if not PROGRESS_JOB_ID_RE.match(job_id):
        abort(404)
    with progress_lock:
        done, total = PROGRESS_DICT.get(job_id, (0, 0))
    return jsonify({"done": done, "total": total})


# Label tampilan untuk badge gerakan (history & detail).
_MOVEMENT_LABELS = {
    "squat_standard": "Squat Biasa",
    "squat_sumo": "Squat Sumo",
    "squat_plie": "Squat Plie",
    "pushup_standard": "Push-up Normal",
    "pushup_wide": "Push-up Lebar",
    "pushup_diamond": "Push-up Diamond",
    "pushup_pike": "Push-up Pike",
    "crunch_standard": "Crunch Biasa",
    "crunch_swimming": "Crunch Swimming",
    "crunch_bicycle": "Crunch Bicycle",
    "back_up": "Back Up",
    "vsit_hold": "V-Sit Hold",
    "arm_circle": "Lingkaran Lengan",
    "bird_dog": "Bird Dog",
    "pushup_close_grip": "Push-up Close Grip",
    "pushup_decline": "Push-up Decline",
    "plank_downward_dog": "Plank Downward Dog",
    "pushup_incline": "Push-up Incline",
    "shoulder_taps": "Shoulder Taps",
    "plank_up_down": "Plank Up-Down",
    "prone_ytw": "Prone Y-T-W",
    "reverse_snow_angel": "Reverse Snow Angel",
    "bicep_curl_self_resisted": "Bicep Curl Self-Resisted",
    "superman": "Superman",
    "pushup_triceps": "Push-up Triceps",
    "wall_walk_hold": "Wall Walk Hold",
    "glute_bridge": "Glute Bridge",
    "donkey_kick": "Donkey Kick",
    "lunge": "Lunge",
    "calf_raise": "Calf Raise",
    "calf_raise_single_leg": "Calf Raise Satu Kaki",
    "calf_raise_pulse": "Calf Raise Pulse",
    "leg_raise": "Leg Raise",
    "single_leg_glute_bridge": "Glute Bridge Satu Kaki",
    "reverse_lunge": "Reverse Lunge",
    "jump_squat": "Jump Squat",
    "seated_calf_raise": "Seated Calf Raise",
    "calf_raise_step": "Calf Raise Step",
}

_MOVEMENT_LABELS_EN = {
    "squat_standard": "Standard Squat",
    "squat_sumo": "Sumo Squat",
    "squat_plie": "Plie Squat",
    "pushup_standard": "Standard Push-up",
    "pushup_wide": "Wide Push-up",
    "pushup_diamond": "Diamond Push-up",
    "pushup_pike": "Pike Push-up",
    "crunch_standard": "Standard Crunch",
    "crunch_swimming": "Swimming Crunch",
    "crunch_bicycle": "Bicycle Crunch",
    "back_up": "Back Extension",
    "vsit_hold": "V-Sit Hold",
    "arm_circle": "Arm Circle",
    "bird_dog": "Bird Dog",
    "pushup_close_grip": "Close-Grip Push-up",
    "pushup_decline": "Decline Push-up",
    "plank_downward_dog": "Downward Dog Plank",
    "pushup_incline": "Incline Push-up",
    "shoulder_taps": "Shoulder Taps",
    "plank_up_down": "Plank Up-Down",
    "prone_ytw": "Prone Y-T-W",
    "reverse_snow_angel": "Reverse Snow Angel",
    "bicep_curl_self_resisted": "Self-Resisted Bicep Curl",
    "superman": "Superman",
    "pushup_triceps": "Triceps Push-up",
    "wall_walk_hold": "Wall Walk Hold",
    "glute_bridge": "Glute Bridge",
    "donkey_kick": "Donkey Kick",
    "lunge": "Lunge",
    "calf_raise": "Calf Raise",
    "calf_raise_single_leg": "Single-Leg Calf Raise",
    "calf_raise_pulse": "Calf Raise Pulse",
    "leg_raise": "Leg Raise",
    "single_leg_glute_bridge": "Single-Leg Glute Bridge",
    "reverse_lunge": "Reverse Lunge",
    "jump_squat": "Jump Squat",
    "seated_calf_raise": "Seated Calf Raise",
    "calf_raise_step": "Calf Raise Step",
}

_MOVEMENT_GROUP_OF = {
    "pushup_standard": "chest",
    "pushup_wide": "chest",
    "pushup_diamond": ("chest", "arms"),
    "pushup_incline": "chest",
    "pushup_decline": "chest",
    "superman": "back",
    "reverse_snow_angel": "back",
    "prone_ytw": "back",
    "bird_dog": "back",
    "back_up": "back",
    "pushup_pike": "shoulders",
    "arm_circle": "shoulders",
    "shoulder_taps": "shoulders",
    "wall_walk_hold": "shoulders",
    "plank_downward_dog": "shoulders",
    "pushup_close_grip": "arms",
    "pushup_triceps": "arms",
    "bicep_curl_self_resisted": "arms",
    "plank_up_down": "arms",
    "crunch_standard": "abdominal",
    "crunch_bicycle": "abdominal",
    "crunch_swimming": "abdominal",
    "vsit_hold": "abdominal",
    "leg_raise": "abdominal",
    "squat_sumo": "hip",
    "squat_plie": "hip",
    "glute_bridge": "hip",
    "donkey_kick": "hip",
    "single_leg_glute_bridge": "hip",
    "squat_standard": "thigh",
    "lunge": "thigh",
    "reverse_lunge": "thigh",
    "jump_squat": "thigh",
    "calf_raise": "calf",
    "calf_raise_single_leg": "calf",
    "calf_raise_pulse": "calf",
    "seated_calf_raise": "calf",
    "calf_raise_step": "calf",
}

# Nama & deskripsi grup: verbatim dari referensi overhaul (Lovable).
_MOVEMENT_GROUPS_UI = [
    {
        "id": "chest",
        "image": "anatomy-chest.png",
        "name": "Chest Muscles",
        "description": "Optimize your chest muscles",
    },
    {
        "id": "back",
        "image": "anatomy-back.png",
        "name": "Back Muscles",
        "description": "Optimize your back muscles",
    },
    {
        "id": "shoulders",
        "image": "anatomy-shoulders.png",
        "name": "Shoulders Muscles",
        "description": "Optimize your shoulders muscles",
    },
    {
        "id": "arms",
        "image": "anatomy-arms.png",
        "name": "Arm Muscles",
        "description": "Optimize your arm muscles",
    },
    {
        "id": "abdominal",
        "image": "anatomy-abdominal.png",
        "name": "Abdominal Muscles",
        "description": "Optimize your abdominal muscles",
    },
    {
        "id": "hip",
        "image": "anatomy-hip.png",
        "name": "Hip Muscles",
        "description": "Optimize your hips muscles",
    },
    {
        "id": "thigh",
        "image": "anatomy-thigh.png",
        "name": "Thigh Muscles",
        "description": "Optimize your thigh muscles",
    },
    {
        "id": "calf",
        "image": "anatomy-calf.png",
        "name": "Calf Muscles",
        "description": "Optimize your calves muscles",
    },
]

_HORIZONTAL_EXERCISE_RE = (
    "Push-up", "Push Up", "Plank", "Extension", "Superman",
    "Bridge", "Thrust", "Crunch", "Leg Raise",
)


def _is_horizontal_exercise(label: str) -> bool:
    lowered = label.lower()
    return any(token.lower() in lowered for token in _HORIZONTAL_EXERCISE_RE)


def _build_movement_groups_ui() -> list[dict]:
    groups = []
    for spec in _MOVEMENT_GROUPS_UI:
        exercises = []
        for movement_id, group_key in _MOVEMENT_GROUP_OF.items():
            # group_key bisa str (satu grup) atau tuple (tampil di banyak
            # grup, mis. diamond push-up di daftar referensi masuk chest & arms).
            if isinstance(group_key, (list, tuple, set)):
                in_group = spec["id"] in group_key
            else:
                in_group = group_key == spec["id"]
            if not in_group:
                continue
            label_id = _MOVEMENT_LABELS.get(
                movement_id, movement_id.replace("_", " ").capitalize()
            )
            label_en = _MOVEMENT_LABELS_EN.get(
                movement_id, movement_id.replace("_", " ").capitalize()
            )
            exercises.append(
                {
                    "slug": movement_id,
                    "name_id": label_id,
                    "name_en": label_en,
                    "horizontal": _is_horizontal_exercise(label_id)
                    or _is_horizontal_exercise(label_en),
                }
            )
        groups.append({**spec, "exercises": exercises})
    return groups


def _movement_label(movement_type: str | None) -> str:
    """Label ramah untuk badge; fallback capitalize untuk baris DB lama."""
    key = (movement_type or "").strip().lower()
    return _MOVEMENT_LABELS.get(key, key.replace("_", " ").capitalize())


_SCORE_LABEL_EN = {
    "Baik": "Good",
    "Cukup": "Fair",
    "Perlu Perbaikan": "Needs Improvement",
}


def _score_label_en(label: str | None) -> str:
    """Terjemahan label skor; fallback teks asli bila di luar pemetaan."""
    return _SCORE_LABEL_EN.get((label or "").strip(), label or "")


def _parse_metric_details(raw) -> dict | None:
    """Parse metric_details; hanya schema_version 1 yang dipakai.

    NULL, JSON invalid, bukan objek, atau versi lain → None agar UI
    memakai fallback kolom lama (tanpa error).
    """
    if not raw:
        return None
    try:
        value = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(value, dict):
        return None
    if value.get("schema_version") != 1:
        return None
    return value


def _parse_angle_data(raw) -> dict | None:
    """Parse angle_data JSON; None bila tidak valid agar UI fallback ke CSV."""
    if not raw:
        return None
    try:
        value = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(value, dict):
        return None
    mode = value.get("mode")
    left = value.get("left")
    right = value.get("right")
    if mode not in ("both", "left", "right"):
        return None
    if not isinstance(left, list) or not isinstance(right, list):
        return None
    return {"mode": mode, "left": left, "right": right}


@app.route("/history")
@login_required
def history():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT id, job_id, timestamp, video_name, score, score_label, reps,"
            " rom, consistency, stability, folder_path, movement_type,"
            " duration_sec, exercise_type, metric_kind, metric_details,"
            " angle_data"
            " FROM analyses WHERE user_id = ?"
            " ORDER BY timestamp DESC, id DESC LIMIT 50",
            (current_user.get_id(),),
        ).fetchall()
    finally:
        conn.close()

    # Format timestamp menjadi lebih rapi (contoh: "31 Okt 2026, 12:13").
    bulan_map = {
        "id": ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"],
        "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    }

    data = []
    angle_map = {}
    for r in rows:
        folder = OUTPUT_DIR / r["job_id"]
        video = next((f.name for f in sorted(folder.glob("squat_annotated.*"))), None)
        angle_csv = find_angle_csv(folder)
        csv_file = angle_csv.name if angle_csv else None
        movement_label = _movement_label(r["movement_type"])
        stored_angles = _parse_angle_data(r["angle_data"])
        angle_map[r["job_id"]] = (
            _chart_angle_series_from_data(stored_angles)
            if stored_angles is not None
            else _chart_angle_series(folder)
        )

        # Format timestamp: ISO → datetime → strftime (ID & EN).
        try:
            dt = datetime.fromisoformat(r["timestamp"])
            month_idx = dt.month - 1
            date_str = dt.strftime(f"%d {bulan_map['id'][month_idx]} %Y, %H:%M")
            date_only = dt.strftime(f"%d {bulan_map['id'][month_idx]} %Y")
            date_str_en = dt.strftime(f"%d {bulan_map['en'][month_idx]} %Y, %H:%M")
            date_only_en = dt.strftime(f"%d {bulan_map['en'][month_idx]} %Y")
        except Exception:
            date_str = r["timestamp"]
            date_only = r["timestamp"]
            date_str_en = r["timestamp"]
            date_only_en = r["timestamp"]
        data.append({
            **dict(r),
            "metric": _parse_metric_details(r["metric_details"]),
            "video_file": video,
            "csv_file": csv_file,
            "movement_label": movement_label,
            "timestamp_label": date_str,
            "date_label": date_only,
            "timestamp_label_en": date_str_en,
            "date_label_en": date_only_en,
            "score_label_en": _score_label_en(r["score_label"]),
        })

    return render_template(
        "activity.html", rows=data, angle_map=angle_map
    )


def _read_angle_series(folder: Path):
    """Baca joint_angle.csv (fallback knee_angle.csv) untuk grafik interaktif."""
    csv_path = find_angle_csv(folder)
    if csv_path is None:
        return None
    left: list = []
    right: list = []
    try:
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            next(reader, None)  # lewati header
            for row in reader:
                if len(row) < 3:
                    continue
                left.append(float(row[1]) if row[1] else None)
                right.append(float(row[2]) if row[2] else None)
    except (OSError, ValueError):
        return None
    has_left = any(v is not None for v in left)
    has_right = any(v is not None for v in right)
    if not has_left and not has_right:
        return None
    mode = "both" if (has_left and has_right) else ("left" if has_left else "right")
    return {"mode": mode, "left": left, "right": right}


_MINI_CHART_MAX_POINTS = 40
_CHART_MAX_POINTS = 120


def _downsample(values: list, max_points: int = _MINI_CHART_MAX_POINTS) -> list:
    """Kurangi jumlah titik seri untuk mini chart tanpa membaca ulang CSV."""
    n = len(values)
    if n <= max_points:
        return values
    step = n / max_points
    return [
        values[n - 1] if i == max_points - 1 else values[min(n - 1, int(i * step))]
        for i in range(max_points)
    ]


def _mini_angle_series(folder: Path):
    """Seri tunggal untuk mini chart activity: rata-rata sisi tersedia, downsampled."""
    data = _read_angle_series(folder)
    if data is None:
        return None
    if data["mode"] == "left":
        series = data["left"]
    elif data["mode"] == "right":
        series = data["right"]
    else:
        series = [
            (l + r) / 2 if (l is not None and r is not None) else (l if l is not None else r)
            for l, r in zip(data["left"], data["right"])
        ]
    series = [v for v in series if v is not None]
    if not series:
        return None
    return _downsample([round(float(v), 1) for v in series])


def _chart_angle_series_from_data(data):
    """Downsample seri sudut (dari DB atau CSV) untuk chart history."""
    if data is None:
        return None
    left = _downsample(data["left"], _CHART_MAX_POINTS)
    right = _downsample(data["right"], _CHART_MAX_POINTS)
    return {
        "mode": data["mode"],
        "left": [round(float(v), 1) if v is not None else None for v in left],
        "right": [round(float(v), 1) if v is not None else None for v in right],
    }


def _chart_angle_series(folder: Path):
    """Seri dua sisi (kiri/kanan) untuk chart kartu history."""
    return _chart_angle_series_from_data(_read_angle_series(folder))


@app.route("/result/<job_id>")
@login_required
def result_detail(job_id: str):
    if not JOB_ID_RE.match(job_id):
        abort(404)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM analyses WHERE job_id = ? AND user_id = ?",
            (job_id, current_user.get_id()),
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        abort(404)

    # Format timestamp
    bulan_map = {
        "id": ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"],
        "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    }
    try:
        dt = datetime.fromisoformat(row["timestamp"])
        month_idx = dt.month - 1
        timestamp_label = dt.strftime(f"%d {bulan_map['id'][month_idx]} %Y, %H:%M")
        timestamp_label_en = dt.strftime(f"%d {bulan_map['en'][month_idx]} %Y, %H:%M")
    except Exception:
        timestamp_label = row["timestamp"]
        timestamp_label_en = row["timestamp"]

    try:
        feedbacks = json.loads(row["feedbacks"]) if row["feedbacks"] else []
    except (ValueError, TypeError):
        feedbacks = []

    folder = OUTPUT_DIR / job_id
    files = {}
    video_name = next(
        (f.name for f in sorted(folder.glob("squat_annotated.*"))), None
    )
    if video_name:
        files["video"] = video_name
    angle_plot = find_angle_plot(folder)
    if angle_plot is not None:
        files["plot"] = angle_plot.name
    angle_csv = find_angle_csv(folder)
    if angle_csv is not None:
        files["csv"] = angle_csv.name

    movement_label = _movement_label(row["movement_type"])
    angle_data = _parse_angle_data(row["angle_data"]) or _read_angle_series(folder)
    return render_template(
        "result.html",
        row=row,
        feedbacks=feedbacks,
        feedbacks_en=feedbacks_en(feedbacks),
        files=files,
        movement_label=movement_label,
        timestamp_label=timestamp_label,
        timestamp_label_en=timestamp_label_en,
        score_label_en=_score_label_en(row["score_label"]),
        angle_data=angle_data,
        metric=_parse_metric_details(row["metric_details"]),
    )


@app.route("/download/<job_id>/<path:filename>")
@login_required
def download_file(job_id: str, filename: str):
    if not JOB_ID_RE.match(job_id):
        abort(404)
    if not _owns_job(job_id):
        abort(404)
    if ".." in filename.split("/"):
        abort(404)
    store = _storage()
    if isinstance(store, SupabaseStorage):
        try:
            url = store.get_presigned_url(
                job_key(job_id, filename),
                download_name=Path(filename).name,
            )
        except StorageError:
            abort(500)
        return redirect(url, code=302)
    return send_from_directory(OUTPUT_DIR / job_id, filename, as_attachment=True)


def _owns_job(job_id: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    try:
        row = conn.execute(
            "SELECT 1 FROM analyses WHERE job_id = ? AND user_id = ?",
            (job_id, current_user.get_id()),
        ).fetchone()
    finally:
        conn.close()
    return row is not None


@app.route("/delete/<job_id>", methods=["POST"])
@login_required
def delete_analysis(job_id: str):
    """Hapus satu riwayat: hanya milik user yang bersangkutan."""
    if not JOB_ID_RE.match(job_id) or not _owns_job(job_id):
        abort(404)

    store = _storage()
    try:
        store.delete_prefix(job_key(job_id))
    except (StorageError, OSError):
        abort(500)

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "DELETE FROM analyses WHERE job_id = ? AND user_id = ?",
            (job_id, current_user.get_id()),
        )
        conn.commit()
    finally:
        conn.close()

    # Hapus folder hasil (video, plot, CSV, sampel). ignore_errors agar
    # kegagalan filesystem tidak mematikan request.
    shutil.rmtree(OUTPUT_DIR / job_id, ignore_errors=True)
    return redirect(url_for("history"))


@app.route("/rename/<job_id>", methods=["POST"])
@login_required
def rename_analysis(job_id: str):
    """Ubah nama tampilan riwayat milik user (file fisik tidak diubah)."""
    if not JOB_ID_RE.match(job_id) or not _owns_job(job_id):
        abort(404)

    new_name = (request.form.get("video_name") or "").strip()[:200]
    if not new_name:
        return redirect(url_for("history"))

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "UPDATE analyses SET video_name = ? WHERE job_id = ? AND user_id = ?",
            (new_name, job_id, current_user.get_id()),
        )
        conn.commit()
    finally:
        conn.close()
    return redirect(url_for("history"))


@app.route("/output/<path:filename>")
@login_required
def output_file(filename: str):
    # Segmen pertama = folder job (req_xxx). Pastikan milik user ini.
    parts = filename.split("/")
    if len(parts) > 1 and JOB_ID_RE.match(parts[0]) and not _owns_job(parts[0]):
        abort(404)
    if ".." in parts:
        abort(404)
    store = _storage()
    if isinstance(store, SupabaseStorage):
        if len(parts) < 2 or not JOB_ID_RE.match(parts[0]):
            abort(404)
        try:
            url = store.get_presigned_url(
                job_key(parts[0], "/".join(parts[1:]))
            )
        except StorageError:
            abort(500)
        return redirect(url, code=302)
    return send_from_directory(OUTPUT_DIR, filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
