"""Lapisan database SQLAlchemy dual-dialect (SQLite lokal / Postgres HF).

Migrasi DB checkpoint 1-2A: modul ini menyediakan engine, session,
skema, model, dan helper bersama. Query sqlite3 di app_flask.py tetap
utuh (lokal); query app_hf.py dipindah bertahap (checkpoint 2B).

# TODO: unify with app_flask.py after 2B/2C (duplikasi intentional)
"""

from __future__ import annotations

import csv
import json
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (
    Column,
    DateTime,
    Engine,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    func,
    inspect,
    select,
    text,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from src.config import settings
from src.report import find_angle_csv

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String, nullable=False, unique=True)
    password_hash = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    full_name = Column(String, nullable=False, server_default="")
    first_name = Column(String, nullable=False, server_default="")
    last_name = Column(String, nullable=False, server_default="")
    job_title = Column(String, nullable=False, server_default="")
    created_at = Column(
        DateTime,
        nullable=True,
        default=lambda: datetime.now(timezone.utc),
    )

    analyses = relationship("Analysis", back_populates="user")


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True)
    job_id = Column(String, nullable=False, unique=True)
    timestamp = Column(String, nullable=False)
    video_name = Column(String, nullable=False)
    score = Column(Float, nullable=True)
    score_label = Column(String, nullable=True)
    reps = Column(Integer, nullable=True)
    rom = Column(Float, nullable=True)
    stability = Column(Float, nullable=True)
    consistency = Column(Float, nullable=True)
    feedbacks = Column(Text, nullable=True)
    folder_path = Column(String, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    movement_type = Column(String, nullable=True, server_default="squat")
    duration_sec = Column(Float, nullable=True)
    exercise_type = Column(String, nullable=True, server_default="dynamic")
    movement_control = Column(Float, nullable=True)
    metric_kind = Column(String, nullable=True)
    metric_details = Column(Text, nullable=True)
    angle_data = Column(Text, nullable=True)

    user = relationship("User", back_populates="analyses")


class PasswordReset(Base):
    __tablename__ = "password_resets"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token_hash = Column(String, nullable=False, unique=True)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)


def _create_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        return create_engine(
            url,
            connect_args={"check_same_thread": False},
        )
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
    )


def _url_from_db_path(db_path) -> str:
    """None → settings.database_url; URL → apa adanya; Path → sqlite URL."""
    if db_path is None:
        return settings.database_url
    value = str(db_path)
    if value.startswith("sqlite") or value.startswith("postgresql"):
        return value
    return f"sqlite:///{Path(value).as_posix()}"


_ENGINES: dict[str, Engine] = {}


def _ensure_schema(target: Engine) -> None:
    """create_all + tambahkan kolom yang belum ada pada DB legacy
    (idempotent; dijalankan sekali per engine baru)."""
    Base.metadata.create_all(target)
    inspector = inspect(target)
    for table_name, columns in _LEGACY_COLUMNS.items():
        existing = {col["name"] for col in inspector.get_columns(table_name)}
        missing = {
            name: ddl for name, ddl in columns.items() if name not in existing
        }
        if not missing:
            continue
        with target.begin() as conn:
            for name, ddl in missing.items():
                conn.execute(
                    text(f"ALTER TABLE {table_name} ADD COLUMN {name} {ddl}")
                )


def _engine_for(db_path=None) -> Engine:
    url = _url_from_db_path(db_path)
    target = _ENGINES.get(url)
    if target is None:
        target = _create_engine(url)
        _ENGINES[url] = target
        _ensure_schema(target)
    return target


# Engine default (settings.database_url) — kompatibel pemakaian lama.
# Skema default DB dijamin oleh init_schema()/init_db() yang dipanggil app.
engine = _create_engine(settings.database_url)
_ENGINES[_url_from_db_path(None)] = engine

# URL database default (settings.database_url); modul app (mis. app_hf)
# mengimpor nama ini agar tetap bisa di-patch per-test (monkeypatch
# app_hf.DB_PATH). Nilai berupa URL (sqlite:///... atau postgresql://...)
# ATAU Path file — keduanya dinormalisasi oleh _url_from_db_path.
DB_PATH = settings.database_url


@contextmanager
def get_session(db_path=None):
    """Context manager sesi SQLAlchemy: commit sukses, rollback error.

    db_path boleh berupa Path SQLite, URL sqlite/postgresql, atau None
    (default settings.database_url). Dipatch-nya app_hf.DB_PATH oleh test
    tetap dihormati karena call site meneruskan db_path secara eksplisit.
    """
    session = sessionmaker(bind=_engine_for(db_path), expire_on_commit=False)()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


_LEGACY_COLUMNS = {
    "users": {
        "full_name": "TEXT NOT NULL DEFAULT ''",
        "email": "TEXT NOT NULL DEFAULT ''",
        "first_name": "TEXT NOT NULL DEFAULT ''",
        "last_name": "TEXT NOT NULL DEFAULT ''",
        "job_title": "TEXT NOT NULL DEFAULT ''",
        "created_at": "DATETIME",
    },
    "analyses": {
        "user_id": "INTEGER",
        "movement_type": "TEXT DEFAULT 'squat'",
        "duration_sec": "REAL",
        "exercise_type": "TEXT DEFAULT 'dynamic'",
        "movement_control": "REAL",
        "metric_kind": "TEXT",
        "metric_details": "TEXT",
        "angle_data": "TEXT",
    },
}


def init_schema(db_path=None) -> None:
    """Buat tabel via create_all, lalu tambahkan kolom yang belum ada
    pada DB legacy (idempotent; aman dipanggil berulang)."""
    _ensure_schema(_engine_for(db_path))


# Alias backward-compat (semantik init_db lama: idempotent).
init_db = init_schema


def count_user_analyses(user_id, *, db_path=None) -> int:
    """Jumlah analisis milik user — selalu INT murni (bukan Row/tuple)."""
    with get_session(db_path) as session:
        return int(
            session.execute(
                select(func.count())
                .select_from(Analysis)
                .where(Analysis.user_id == user_id)
            ).scalar_one()
        )


def get_user_by_id(user_id, *, db_path=None) -> User | None:
    with get_session(db_path) as session:
        return session.get(User, int(user_id))


def get_user_by_username(username: str, *, db_path=None) -> User | None:
    with get_session(db_path) as session:
        return session.execute(
            select(User).where(User.username == username)
        ).scalar_one_or_none()


def create_user(
    username: str,
    password_hash: str,
    email: str = "",
    *,
    db_path=None,
) -> User | None:
    """Insert user baru; None bila username/email sudah dipakai."""
    try:
        with get_session(db_path) as session:
            user = User(
                username=username,
                password_hash=password_hash,
                email=email,
            )
            session.add(user)
            session.flush()
            return user
    except IntegrityError:
        return None


def get_user_password_hash(username: str, *, db_path=None) -> str:
    """Hash password tersimpan; "" bila user tidak ada (semantik _get_hash)."""
    with get_session(db_path) as session:
        return (
            session.execute(
                select(User.password_hash).where(User.username == username)
            ).scalar_one_or_none()
            or ""
        )


def parse_metric_details(raw) -> dict | None:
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


def parse_angle_data(raw) -> dict | None:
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


def read_angle_series(folder: Path):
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


_CHART_MAX_POINTS = 120


def _downsample(values: list, max_points: int) -> list:
    n = len(values)
    if n <= max_points:
        return values
    step = n / max_points
    return [
        values[n - 1] if i == max_points - 1 else values[min(n - 1, int(i * step))]
        for i in range(max_points)
    ]


def chart_angle_series_from_data(data):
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


SCORE_LABEL_EN = {
    "Baik": "Good",
    "Cukup": "Fair",
    "Perlu Perbaikan": "Needs Improvement",
}


def score_label_en(label: str | None) -> str:
    """Terjemahan label skor; fallback teks asli bila di luar pemetaan."""
    return SCORE_LABEL_EN.get((label or "").strip(), label or "")
