"""Konfigurasi terpusat GymCatch, dibaca dari environment.

Modul ini sengaja tidak mengimpor Flask/SQLAlchemy agar aman dipakai di
mana pun (app, test, tooling). Nilai default menjaga perilaku lama:
SQLite lokal + storage lokal + batas upload 20 MB.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass  # python-dotenv belum terinstall (misal di HF Spaces)

BASE_DIR = Path(__file__).resolve().parents[1]

DEFAULT_SECRET_KEY = "gymcatch-dev-secret-prototype"


def _env_str(env: Mapping[str, str], name: str, default: str) -> str:
    value = env.get(name)
    if value is None or value.strip() == "":
        return default
    return value


def _env_int(env: Mapping[str, str], name: str, default: int) -> int:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default


def _env_path(env: Mapping[str, str], name: str, default: Path) -> Path:
    return Path(_env_str(env, name, str(default))).expanduser()


@dataclass(frozen=True)
class Settings:
    base_dir: Path
    db_path: Path
    output_dir: Path
    model_path: Path
    max_file_size_mb: int
    database_url: str
    storage_backend: str
    supabase_url: str
    supabase_service_role_key: str
    supabase_bucket: str
    max_videos_per_user: int
    secret_key: str
    app_base_url: str
    host: str
    port: int
    r2_account_id: str
    r2_access_key_id: str
    r2_secret_access_key: str
    r2_bucket: str
    r2_endpoint: str


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Bangun Settings dari mapping env (default: os.environ saat dipanggil)."""
    source = os.environ if env is None else env
    db_path = _env_path(source, "GYMCATCH_DB_PATH", BASE_DIR / "history.db")
    default_database_url = f"sqlite:///{db_path.as_posix()}"
    return Settings(
        base_dir=BASE_DIR,
        db_path=db_path,
        output_dir=_env_path(source, "GYMCATCH_OUTPUT_DIR", BASE_DIR / "output"),
        model_path=_env_path(
            source,
            "GYMCATCH_MODEL_PATH",
            BASE_DIR / "models" / "pose_landmarker_full.task",
        ),
        max_file_size_mb=_env_int(source, "GYMCATCH_MAX_FILE_SIZE_MB", 20),
        database_url=_env_str(source, "DATABASE_URL", default_database_url),
        storage_backend=_env_str(source, "STORAGE_BACKEND", "local"),
        supabase_url=_env_str(source, "SUPABASE_URL", ""),
        supabase_service_role_key=_env_str(
            source, "SUPABASE_SERVICE_ROLE_KEY", ""
        ),
        supabase_bucket=_env_str(
            source, "SUPABASE_BUCKET", "gymcatch-videos"
        ),
        max_videos_per_user=_env_int(
            source, "GYMCATCH_MAX_VIDEOS_PER_USER", 10
        ),
        secret_key=_env_str(source, "SECRET_KEY", DEFAULT_SECRET_KEY),
        app_base_url=_env_str(source, "APP_BASE_URL", "http://localhost:5000"),
        host=_env_str(source, "HOST", "0.0.0.0"),
        port=_env_int(source, "PORT", 5000),
        r2_account_id=_env_str(source, "R2_ACCOUNT_ID", ""),
        r2_access_key_id=_env_str(source, "R2_ACCESS_KEY_ID", ""),
        r2_secret_access_key=_env_str(source, "R2_SECRET_ACCESS_KEY", ""),
        r2_bucket=_env_str(source, "R2_BUCKET", ""),
        r2_endpoint=_env_str(source, "R2_ENDPOINT", ""),
    )


settings = load_settings()
