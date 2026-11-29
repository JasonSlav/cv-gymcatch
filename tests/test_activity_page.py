"""Test halaman Activity: payload grafik hanya di detail, bukan di list."""

import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_IMPORT_TMP = Path(tempfile.mkdtemp(prefix="gymcatch-activity-test-"))
os.environ["GYMCATCH_DB_PATH"] = str(_IMPORT_TMP / "import.db")

import app_flask  # noqa: E402


def _prepare(tmp_path, monkeypatch):
    db_path = tmp_path / "activity.db"
    output_dir = tmp_path / "output"
    output_dir.mkdir(exist_ok=True)

    app_flask.init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO users (id, username, password_hash, full_name, email)"
            " VALUES (1, 'tester', 'x', '', 'tester@example.com')"
        )
        (output_dir / "req_000000000001").mkdir(parents=True, exist_ok=True)
        conn.execute(
            "INSERT INTO analyses (job_id, timestamp, video_name, score,"
            " score_label, reps, rom, stability, consistency, feedbacks,"
            " folder_path, user_id, movement_type, duration_sec, exercise_type)"
            " VALUES ('req_000000000001', '2026-11-19T10:00:00', 'squat.mp4',"
            " 80, 'Baik', 5, 120, 95, 0.9, ?, ?, 1, 'squat_standard',"
            " NULL, 'dynamic')",
            (json.dumps([]), "output/req_000000000001"),
        )
        conn.commit()
    finally:
        conn.close()

    monkeypatch.setattr(app_flask, "DB_PATH", db_path)
    monkeypatch.setattr(app_flask, "OUTPUT_DIR", output_dir)
    app_flask.app.config["TESTING"] = True

    client = app_flask.app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = "1"
        session["_fresh"] = True
    return client, output_dir


def test_history_list_has_no_angle_payload(tmp_path, monkeypatch):
    client, _ = _prepare(tmp_path, monkeypatch)

    response = client.get("/history")
    assert response.status_code == 200
    body = response.get_data(as_text=True)

    assert "activity-chart" not in body
    assert 'id="angle-data"' not in body
    assert "activity-username" in body
    assert 'data-id="Aktivitas tester"' not in body


def test_detail_keeps_angle_chart(tmp_path, monkeypatch):
    client, output_dir = _prepare(tmp_path, monkeypatch)
    csv_path = output_dir / "req_000000000001" / "joint_angle.csv"
    csv_path.write_text(
        "frame,left_knee_angle_deg,right_knee_angle_deg,left_valid,right_valid\n"
        "0,170.0,171.0,1,1\n"
        "1,160.0,161.0,1,1\n",
        encoding="utf-8",
    )

    response = client.get("/result/req_000000000001")
    assert response.status_code == 200
    body = response.get_data(as_text=True)

    assert 'id="angleChart"' in body
    assert '"left"' in body
    assert '"mode"' in body
