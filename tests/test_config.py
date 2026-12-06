from pathlib import Path

from src.config import BASE_DIR, DEFAULT_SECRET_KEY, load_settings


def test_load_settings_defaults():
    s = load_settings({})
    assert s.max_file_size_mb == 20
    assert s.storage_backend == "local"
    assert s.db_path == BASE_DIR / "history.db"
    assert s.output_dir == BASE_DIR / "output"
    assert s.model_path == BASE_DIR / "models" / "pose_landmarker_full.task"
    assert s.database_url == f"sqlite:///{(BASE_DIR / 'history.db').as_posix()}"
    assert s.secret_key == DEFAULT_SECRET_KEY
    assert s.host == "0.0.0.0"
    assert s.port == 5000


def test_load_settings_env_overrides():
    s = load_settings(
        {
            "GYMCATCH_MAX_FILE_SIZE_MB": "35",
            "STORAGE_BACKEND": "r2",
            "GYMCATCH_DB_PATH": "/tmp/custom.db",
            "GYMCATCH_OUTPUT_DIR": "/tmp/out",
            "GYMCATCH_MODEL_PATH": "/tmp/model.task",
            "DATABASE_URL": "postgresql+psycopg://u:p@host/db",
            "SECRET_KEY": "rahasia",
            "APP_BASE_URL": "https://contoh.test",
            "HOST": "127.0.0.1",
            "PORT": "7860",
            "R2_BUCKET": "gymcatch",
        }
    )
    assert s.max_file_size_mb == 35
    assert s.storage_backend == "r2"
    assert s.db_path == Path("/tmp/custom.db")
    assert s.output_dir == Path("/tmp/out")
    assert s.model_path == Path("/tmp/model.task")
    assert s.database_url == "postgresql+psycopg://u:p@host/db"
    assert s.secret_key == "rahasia"
    assert s.app_base_url == "https://contoh.test"
    assert s.host == "127.0.0.1"
    assert s.port == 7860
    assert s.r2_bucket == "gymcatch"


def test_load_settings_invalid_int_falls_back():
    assert load_settings({"GYMCATCH_MAX_FILE_SIZE_MB": "bukan-angka"}).max_file_size_mb == 20
    assert load_settings({"GYMCATCH_MAX_FILE_SIZE_MB": ""}).max_file_size_mb == 20
    assert load_settings({"PORT": "abc"}).port == 5000


def test_load_settings_blank_string_falls_back():
    s = load_settings({"STORAGE_BACKEND": "   ", "SECRET_KEY": ""})
    assert s.storage_backend == "local"
    assert s.secret_key == DEFAULT_SECRET_KEY
