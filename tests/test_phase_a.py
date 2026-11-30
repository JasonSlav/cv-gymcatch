"""Fase A: regresi audit (warna chart, nav, i18n, print, job_id, feedback EN)."""

import io
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_IMPORT_TMP = Path(tempfile.mkdtemp(prefix="gymcatch-phase-a-test-"))
os.environ["GYMCATCH_DB_PATH"] = str(_IMPORT_TMP / "import.db")

import app_flask  # noqa: E402
from src.feedback_i18n import FEEDBACK_EN  # noqa: E402

STATIC_CSS = Path(app_flask.__file__).parent / "static" / "css" / "site.css"
STATIC_JS = Path(app_flask.__file__).parent / "static" / "js" / "site.js"
STATIC_CHARTS = Path(app_flask.__file__).parent / "static" / "js" / "charts.js"
BASE_HTML = Path(app_flask.__file__).parent / "templates" / "base.html"


def _make_client(tmp_path, monkeypatch, authenticated=True):
    db_path = tmp_path / "phase-a.db"
    output_dir = tmp_path / "output"
    output_dir.mkdir(exist_ok=True)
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
    monkeypatch.setattr(app_flask, "OUTPUT_DIR", output_dir)
    app_flask.app.config["TESTING"] = True

    client = app_flask.app.test_client()
    if authenticated:
        with client.session_transaction() as session:
            session["_user_id"] = "1"
            session["_fresh"] = True
    return client, output_dir


def _meta_token(client):
    body = client.get("/").get_data(as_text=True)
    import re

    match = re.search(r'name="csrf-token" content="([^"]+)"', body)
    assert match is not None
    return match.group(1)


# ---------------------------------------------------------------- 1. Chart.js
def test_charts_use_hex_primary_not_oklch():
    src = STATIC_CHARTS.read_text(encoding="utf-8")
    assert "#befd0e" in src
    assert "getComputedStyle" not in src


# ------------------------------------------------------------------- 2. Nav
def test_guest_nav_login_active_on_auth_pages(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=False)

    login = client.get("/login").get_data(as_text=True)
    assert 'class="nav-link active"' in login
    assert "Masuk" in login

    home = client.get("/").get_data(as_text=True)
    # Di home yang aktif adalah tautan Home, bukan Masuk.
    assert 'class="nav-link active" href="/login"' not in home
    assert 'class="nav-link active" href="/"' in home


def test_auth_nav_profile_active(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch)
    profile = client.get("/profile").get_data(as_text=True)
    nav = profile.split("</nav>", 1)[0]
    assert 'class="nav-link active"' in nav
    assert "Profil" in nav
    assert 'href="/login"' not in nav


def test_desktop_nav_btn_sm_rule_removed():
    css = STATIC_CSS.read_text(encoding="utf-8")
    assert ".desktop-nav .btn-sm" not in css


# ---------------------------------------------- 3. Pilih/Terpilih via T dict
def test_select_button_uses_translation_dict():
    js = STATIC_JS.read_text(encoding="utf-8")
    assert "T[currentLang].select" in js
    assert "data-text-select" not in js

    home = Path(app_flask.__file__).parent / "templates" / "home.html"
    html = home.read_text(encoding="utf-8")
    assert "data-text-select" not in html
    assert "data-text-selected" not in html


def test_sitejs_uses_mutable_current_lang():
    js = STATIC_JS.read_text(encoding="utf-8")
    assert "let currentLang" in js
    assert "currentLang = btn.dataset.lang" in js


# ---------------------------------------------------- 5. Print header + date
def test_print_header_css_and_script():
    css = STATIC_CSS.read_text(encoding="utf-8")
    assert ".print-header {\n    display: block !important;" in css

    js = STATIC_JS.read_text(encoding="utf-8")
    assert "beforeprint" in js
    assert "setPrintDate" in js
    assert "Intl.DateTimeFormat" in js

    result_html = (
        Path(app_flask.__file__).parent / "templates" / "result.html"
    ).read_text(encoding="utf-8")
    assert 'id="print-date"' in result_html
    assert 'data-id="Dicetak pada:"' in result_html


# ------------------------------------------------------- 6-7. Bilingual data
def _insert_history_row(db_path):
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO analyses (job_id, timestamp, video_name, score,"
            " score_label, reps, rom, stability, consistency, feedbacks,"
            " folder_path, user_id, movement_type, duration_sec, exercise_type)"
            " VALUES ('req_000000000001', '2026-08-19T10:00:00', 'squat.mp4',"
            " 80, 'Baik', 5, 120, 95, 0.9, ?, ?, 1, 'squat_standard',"
            " NULL, 'dynamic')",
            (json.dumps(["Kedalaman squat sudah sangat baik."]),
             "output/req_000000000001"),
        )
        conn.commit()
    finally:
        conn.close()


def test_history_dates_and_score_label_bilingual(tmp_path, monkeypatch):
    client, output_dir = _make_client(tmp_path, monkeypatch)
    _insert_history_row(tmp_path / "phase-a.db")
    (output_dir / "req_000000000001").mkdir(exist_ok=True)

    body = client.get("/history").get_data(as_text=True)
    assert "19 Agu 2026" in body
    assert "19 Aug 2026" in body
    assert 'data-id="Baik"' in body
    assert 'data-en="Good"' in body


def test_detail_dates_feedback_score_bilingual(tmp_path, monkeypatch):
    client, output_dir = _make_client(tmp_path, monkeypatch)
    _insert_history_row(tmp_path / "phase-a.db")
    (output_dir / "req_000000000001").mkdir(exist_ok=True)

    body = client.get("/result/req_000000000001").get_data(as_text=True)
    assert "19 Agu 2026, 10:00" in body
    assert "19 Aug 2026, 10:00" in body
    assert 'data-en="Good"' in body
    # Feedback list bilingual (data-id pesan asli, data-en terjemahan).
    assert 'data-id="Kedalaman squat sudah sangat baik."' in body
    assert 'data-en="Squat depth is excellent."' in body


def test_feedback_i18n_covers_full_registry():
    for name, cfg in app_flask.get_movement_config.__globals__[
        "_MOVEMENTS"
    ].items():
        rules = cfg.feedback_rules
        for attr in ("low_rom", "good_rom", "low_consistency", "low_stability"):
            assert getattr(rules, attr) in FEEDBACK_EN, f"{name}.{attr}"
        control = getattr(cfg, "control_rules", None)
        if control is not None:
            assert control.low_control in FEEDBACK_EN, f"{name}.low_control"


def test_feedback_i18n_fallback():
    from src.feedback_i18n import feedback_en, feedbacks_en

    assert feedback_en("Pesan tak dikenal.") == "Pesan tak dikenal."
    assert feedbacks_en(["Kedalaman squat sudah sangat baik."]) == [
        "Squat depth is excellent."
    ]


# --------------------------------------------------- 8. Error key i18n keys
def test_error_keys_present_in_translation_dict():
    t = BASE_HTML.read_text(encoding="utf-8")
    for key in ("err_no_video", "err_bad_format", "err_too_large",
                "err_csrf", "err_pipeline_error", "err_server_error"):
        assert key in t


def test_sitejs_prefers_error_key():
    js = STATIC_JS.read_text(encoding="utf-8")
    assert "error_key" in js
    assert "'err_' + key" in js


# ------------------------------------------------------ 9. job_id eksplisit
def _fake_pipeline_result(out_dir: Path):
    job_dir = out_dir / "req_aaaaaaaaaaaa"
    job_dir.mkdir(parents=True, exist_ok=True)
    video = job_dir / "squat_annotated.webm"
    video.write_bytes(b"fake")
    side = SimpleNamespace(rep_count=3, rom=110.0, consistency=0.85, side="left")
    return SimpleNamespace(
        display_mode="both",
        left_analysis=side,
        right_analysis=SimpleNamespace(
            rep_count=2, rom=105.0, consistency=0.8, side="right"
        ),
        score_side=None,
        metric_kind="reps",
        score=85.0,
        score_label="Baik",
        stability=93.2,
        duration_sec=12.3,
        movement_control=88.0,
        movement_control_details={"score": 88.0},
        movement_type="squat_standard",
        exercise_type="dynamic",
        feedback_list=["Kedalaman squat sudah sangat baik."],
        process_sec=1.23,
        sample_frames=[],
        plot_path=None,
        left_angles=[170.0, 160.0],
        right_angles=[171.0, 161.0],
        metric_details=None,
        annotated_video_path=video,
    )


def test_analyze_json_includes_job_id(tmp_path, monkeypatch):
    client, output_dir = _make_client(tmp_path, monkeypatch)
    fake = _fake_pipeline_result(output_dir)
    monkeypatch.setattr(app_flask, "analyze_video", lambda **kwargs: fake)

    token = _meta_token(client)
    response = client.post(
        "/analyze",
        data={
            "job_id": "req_bbbbbbbbbbbb",
            "movement_type": "squat_standard",
            "video": (io.BytesIO(b"fake-video"), "clip.mp4"),
        },
        content_type="multipart/form-data",
        headers={"X-CSRFToken": token},
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["job_id"] == "req_aaaaaaaaaaaa"

    # job_id folder hasil juga tersimpan di DB.
    conn = sqlite3.connect(tmp_path / "phase-a.db")
    try:
        row = conn.execute(
            "SELECT job_id FROM analyses WHERE user_id = 1"
        ).fetchall()
    finally:
        conn.close()
    assert ("req_aaaaaaaaaaaa",) in row
