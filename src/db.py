"""Lapisan database SQLAlchemy dual-dialect (SQLite lokal / Postgres HF).

Checkpoint 1 migrasi DB: modul ini hanya menyediakan engine, session,
skema, dan model. Query sqlite3 di app_flask.py / app_hf.py masih utuh
dan baru dipindah bertahap (checkpoint 2-3).
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    inspect,
    text,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from src.config import settings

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


def _create_engine(url: str):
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


engine = _create_engine(settings.database_url)
_SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def get_session():
    """Context manager sesi SQLAlchemy: commit sukses, rollback error."""
    session = _SessionLocal()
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


def init_schema() -> None:
    """Buat tabel via create_all, lalu tambahkan kolom yang belum ada
    pada DB legacy (idempotent; aman dipanggil berulang)."""
    Base.metadata.create_all(engine)
    inspector = inspect(engine)
    for table_name, columns in _LEGACY_COLUMNS.items():
        existing = {col["name"] for col in inspector.get_columns(table_name)}
        missing = {
            name: ddl for name, ddl in columns.items() if name not in existing
        }
        if not missing:
            continue
        with engine.begin() as conn:
            for name, ddl in missing.items():
                conn.execute(
                    text(f"ALTER TABLE {table_name} ADD COLUMN {name} {ddl}")
                )
