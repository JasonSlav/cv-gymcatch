"""Test proteksi CSRF global dan token pada form/fetch."""

import os
import re
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_IMPORT_TMP = Path(tempfile.mkdtemp(prefix="gymcatch-csrf-test-"))
os.environ["GYMCATCH_DB_PATH"] = str(_IMPORT_TMP / "import.db")

import app_flask  # noqa: E402

FORM_TOKEN_RE = re.compile(r'name="csrf_token" value="([^"]+)"')
META_TOKEN_RE = re.compile(r'name="csrf-token" content="([^"]+)"')


def _make_client(tmp_path, monkeypatch, authenticated=True):
    db_path = tmp_path / "csrf.db"
    app_flask.init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO users (id, username, password_hash, full_name, email)"
            " VALUES (1, 'tester', 'x', '', 'tester@example.com')"
        )
        conn.commit()
    finally:
        conn.close()

    monkeypatch.setattr(app_flask, "DB_PATH", db_path)
    monkeypatch.setattr(app_flask, "OUTPUT_DIR", tmp_path / "output")
    app_flask.app.config["TESTING"] = True

    client = app_flask.app.test_client()
    if authenticated:
        with client.session_transaction() as session:
            session["_user_id"] = "1"
            session["_fresh"] = True
    return client


def _form_token(client, path):
    body = client.get(path).get_data(as_text=True)
    match = FORM_TOKEN_RE.search(body)
    assert match is not None
    return match.group(1)


def _meta_token(client):
    body = client.get("/").get_data(as_text=True)
    match = META_TOKEN_RE.search(body)
    assert match is not None
    return match.group(1)


def test_login_post_requires_csrf(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch, authenticated=False)

    rejected = client.post(
        "/login", data={"username": "tester", "password": "wrong"}
    )
    assert rejected.status_code == 400

    token = _form_token(client, "/login")
    accepted = client.post(
        "/login",
        data={
            "username": "tester",
            "password": "wrong",
            "csrf_token": token,
        },
    )
    assert accepted.status_code == 200
    assert "Username atau password salah." in accepted.get_data(as_text=True)


def test_public_forms_include_csrf_token(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch, authenticated=False)

    for path in ("/login", "/register", "/forgot-password"):
        assert _form_token(client, path)


def test_authenticated_forms_include_csrf_token(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)

    profile = client.get("/profile").get_data(as_text=True)
    assert profile.count('name="csrf_token"') == 3
    assert profile.count('action="/logout"') >= 1

    history = client.get("/history").get_data(as_text=True)
    assert 'name="csrf-token"' in history


def test_logout_requires_post_with_csrf(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)

    rejected = client.post("/logout")
    assert rejected.status_code == 400

    token = _meta_token(client)
    accepted = client.post("/logout", data={"csrf_token": token})
    assert accepted.status_code == 302
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_analyze_requires_csrf_header(tmp_path, monkeypatch):
    client = _make_client(tmp_path, monkeypatch)

    rejected = client.post("/analyze", data={})
    assert rejected.status_code == 400
    assert rejected.get_json()["error_key"] == "csrf"

    token = _meta_token(client)
    accepted = client.post(
        "/analyze",
        data={},
        headers={"X-CSRFToken": token},
    )
    assert accepted.status_code == 400
    assert accepted.get_json()["error_key"] == "no_video"
