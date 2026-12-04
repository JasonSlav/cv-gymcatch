"""Test halaman Activity: mini chart di list, chart penuh di detail."""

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


def test_history_list_has_mini_chart_payload(tmp_path, monkeypatch):
    client, output_dir = _prepare(tmp_path, monkeypatch)
    csv_path = output_dir / "req_000000000001" / "joint_angle.csv"
    csv_path.write_text(
        "frame,left_knee_angle_deg,right_knee_angle_deg,left_valid,right_valid\n"
        "0,170.0,171.0,1,1\n"
        "1,160.0,161.0,1,1\n",
        encoding="utf-8",
    )

    response = client.get("/history")
    assert response.status_code == 200
    body = response.get_data(as_text=True)

    assert 'class="activity-hero"' in body
    assert 'class="activity-title"' in body
    assert 'class="activity-search"' in body
    assert 'class="page-wrap activity-page"' in body
    assert ">History<" in body
    assert 'class="activity-left"' in body
    assert 'class="score-block"' in body
    assert 'class="mini-metrics"' in body
    assert 'class="activity-card-head"' in body
    assert 'class="chart-box"' in body
    assert 'class="activity-chart"' in body
    assert "data-series=" in body
    assert '"mode": "both"' in body
    assert '"left"' in body
    assert '"right"' in body
    assert "170.0" in body
    assert "160.0" in body
    assert 'class="activity-top"' not in body
    assert 'class="activity-main"' not in body

    # Chart detail (script id="angle-data") hanya ada di halaman detail.
    assert 'id="angle-data"' not in body


def test_mini_angle_series_downsamples():
    folder = Path(tempfile.mkdtemp(prefix="gymcatch-mini-"))
    csv_path = folder / "joint_angle.csv"
    csv_path.write_text(
        "frame,left_knee_angle_deg,right_knee_angle_deg,left_valid,right_valid\n"
        + "".join(f"{i},{90.0 + i},{91.0 + i},1,1\n" for i in range(100)),
        encoding="utf-8",
    )
    series = app_flask._mini_angle_series(folder)
    assert series is not None
    assert len(series) == app_flask._MINI_CHART_MAX_POINTS
    assert series[0] == 90.5  # rata-rata L/R titik pertama
    assert series[-1] == 189.5


def test_chart_angle_series_preserves_sides_and_downsamples():
    folder = Path(tempfile.mkdtemp(prefix="gymcatch-chart-"))
    csv_path = folder / "joint_angle.csv"
    csv_path.write_text(
        "frame,left_knee_angle_deg,right_knee_angle_deg,left_valid,right_valid\n"
        + "".join(f"{i},{90.0 + i},{91.0 + i},1,1\n" for i in range(200)),
        encoding="utf-8",
    )
    series = app_flask._chart_angle_series(folder)
    assert series is not None
    assert series["mode"] == "both"
    assert len(series["left"]) == app_flask._CHART_MAX_POINTS
    assert len(series["right"]) == app_flask._CHART_MAX_POINTS
    assert series["left"][0] == 90.0
    assert series["right"][0] == 91.0
    assert series["left"][-1] == 289.0
    assert series["right"][-1] == 290.0


def test_detail_keeps_full_angle_chart(tmp_path, monkeypatch):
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

    assert 'class="activity-hero"' in body
    assert 'class="activity-title"' in body
    assert 'class="detail-grid"' in body
    assert "video-card" in body
    assert "score-panel" in body
    assert 'class="detail-metrics"' in body
    assert 'class="back-row"' in body
    assert 'id="angleChart"' in body
    assert '"left"' in body
    assert '"mode"' in body
