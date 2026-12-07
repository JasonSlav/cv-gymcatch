"""Test endpoint JSON API HF: profil, reset password, dan rename history."""

import os
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_IMPORT_TMP = Path(tempfile.mkdtemp(prefix="gymcatch-hf-api-test-"))
os.environ["GYMCATCH_DB_PATH"] = str(_IMPORT_TMP / "import.db")

import app_flask  # noqa: E402
import app_hf  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402


def _setup(tmp_path, monkeypatch, with_analysis=False):
    tmp_path = Path(tmp_path)
    db_path = tmp_path / "hf-api.db"
    output_dir = tmp_path / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    app_flask.init_db(db_path)

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO users (id, username, password_hash, email)"
            " VALUES (1, 'tester', ?, 'tester@example.com')",
            (generate_password_hash("secret123"),),
        )
        if with_analysis:
            conn.execute(
                "INSERT INTO analyses (job_id, timestamp, video_name, score,"
                " score_label, reps, rom, stability, consistency, feedbacks,"
                " folder_path, user_id, movement_type, duration_sec,"
                " exercise_type) VALUES ('req_000000000001',"
                " '2026-08-19T10:00:00', 'squat.mp4', 80, 'Baik', 5,"
                " 120, 95, 0.9, '[]', 'output/req_000000000001', 1,"
                " 'squat_standard', NULL, 'dynamic')"
            )
        conn.commit()
    finally:
        conn.close()

    monkeypatch.setattr(app_flask, "DB_PATH", db_path)
    monkeypatch.setattr(app_flask, "OUTPUT_DIR", output_dir)
    monkeypatch.setattr(app_hf, "DB_PATH", db_path)
    monkeypatch.setattr(app_hf, "OUTPUT_DIR", output_dir)
    return TestClient(app_hf.app), db_path


def _auth_headers():
    token = app_hf.token_serializer.dumps({"uid": 1, "username": "tester"})
    return {"X-App-Token": f"Bearer {token}"}


def test_profile_and_password_reset(tmp_path, monkeypatch):
    client, _ = _setup(tmp_path, monkeypatch)
    headers = _auth_headers()

    me = client.get("/api/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "tester@example.com"
    assert me.json()["videos_used"] == 0

    updated = client.post(
        "/api/profile",
        headers=headers,
        json={
            "first_name": "Test",
            "last_name": "User",
            "job_title": "QA",
            "email": "tester2@example.com",
            "old_password": "secret123",
            "new_password": "newpass1",
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["first_name"] == "Test"
    assert body["last_name"] == "User"
    assert body["full_name"] == "Test User"
    assert body["email"] == "tester2@example.com"

    old_login = client.post(
        "/api/login",
        json={"username": "tester", "password": "secret123"},
    )
    assert old_login.status_code == 401
    new_login = client.post(
        "/api/login",
        json={"username": "tester", "password": "newpass1"},
    )
    assert new_login.status_code == 200

    forgot = client.post(
        "/api/forgot-password",
        json={"email": "tester2@example.com"},
    )
    assert forgot.status_code == 200
    reset_token = forgot.json()["token"]

    mismatch = client.post(
        "/api/reset-password",
        json={
            "token": reset_token,
            "new_password": "another1",
            "confirm_password": "different",
        },
    )
    assert mismatch.status_code == 400
    assert mismatch.json()["error_key"] == "password_mismatch"

    reset = client.post(
        "/api/reset-password",
        json={
            "token": reset_token,
            "new_password": "another1",
            "confirm_password": "another1",
        },
    )
    assert reset.status_code == 200
    assert reset.json() == {"status": "ok"}

    reset_login = client.post(
        "/api/login",
        json={"username": "tester", "password": "another1"},
    )
    assert reset_login.status_code == 200


def test_profile_and_reset_validation(tmp_path, monkeypatch):
    client, _ = _setup(tmp_path, monkeypatch)
    headers = _auth_headers()

    wrong_old = client.post(
        "/api/profile",
        headers=headers,
        json={"old_password": "wrong", "new_password": "newpass1"},
    )
    assert wrong_old.status_code == 400
    assert wrong_old.json()["error_key"] == "bad_old_password"

    duplicate = client.post("/api/register", json={
        "username": "other",
        "password": "other1",
        "email": "tester@example.com",
    })
    assert duplicate.status_code == 400
    assert duplicate.json()["error_key"] == "email_taken"

    unknown = client.post(
        "/api/forgot-password",
        json={"email": "missing@example.com"},
    )
    assert unknown.status_code == 404
    assert unknown.json()["error_key"] == "email_not_found"

    invalid = client.post(
        "/api/reset-password",
        json={
            "token": "not-a-token",
            "new_password": "newpass1",
            "confirm_password": "newpass1",
        },
    )
    assert invalid.status_code == 400
    assert invalid.json()["error_key"] == "reset_invalid"


def test_rename_history(tmp_path, monkeypatch):
    client, db_path = _setup(tmp_path, monkeypatch, with_analysis=True)
    headers = _auth_headers()

    renamed = client.post(
        "/api/rename/req_000000000001",
        headers=headers,
        json={"video_name": "Renamed Squat"},
    )
    assert renamed.status_code == 200
    assert renamed.json() == {
        "job_id": "req_000000000001",
        "original_name": "Renamed Squat",
    }

    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            "SELECT video_name FROM analyses WHERE job_id = ?",
            ("req_000000000001",),
        ).fetchone()
    finally:
        conn.close()
    assert row[0] == "Renamed Squat"

    missing = client.post(
        "/api/rename/req_000000000001",
        headers=headers,
        json={"video_name": "   "},
    )
    assert missing.status_code == 400
    assert missing.json()["error_key"] == "missing_fields"

    not_found = client.post(
        "/api/rename/req_999999999999",
        headers=headers,
        json={"video_name": "Nope"},
    )
    assert not_found.status_code == 404
    assert not_found.json()["error_key"] == "not_found"
