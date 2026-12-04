"""Fase B: regresi (CSS duplikat, aset, Chart.js per halaman, Embla lokal)."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_IMPORT_TMP = Path(tempfile.mkdtemp(prefix="gymcatch-phase-b-test-"))
os.environ["GYMCATCH_DB_PATH"] = str(_IMPORT_TMP / "import.db")

import app_flask  # noqa: E402

ROOT = Path(app_flask.__file__).parent
TEMPLATES = ROOT / "templates"
STATIC = ROOT / "static"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# ------------------------------------------------------------ 1. CSS duplikat
def test_css_no_duplicate_upload_error():
    css = _read(STATIC / "css" / "site.css")
    assert css.count(".upload-error {") == 1


def test_css_no_duplicate_dialog_actions():
    css = _read(STATIC / "css" / "site.css")
    assert css.count(".dialog-actions {") == 1


def test_css_exercise_item_keeps_effective_rule():
    css = _read(STATIC / "css" / "site.css")
    # Satu rule efektif; override media yang mengecilkan row dihapus agar
    # ukuran mengikuti komponen latest.
    assert css.count(".exercise-item {") == 1
    assert "cursor: pointer;\n  transition: border-color 0.2s;" in css
    assert ".exercise-item:hover" in css


def test_home_analyze_layout_matches_tailwind_sizing():
    css = _read(STATIC / "css" / "site.css")
    assert "[hidden] {\n    display: none !important;\n  }" in css
    assert ".home-page .movement-section,\n.home-page .movement-section *," in css
    assert "box-sizing: border-box;" in css
    assert "flex: 0 0 291px;" in css
    assert "overflow: visible;" in css
    assert "user-select: none;" in css


# ------------------------------------------------------------- 2. Aset mati
def test_unused_assets_removed():
    for name in (
        "card_crunch.png",
        "card_pushup.png",
        "card_squat.png",
        "logo_koribantes.png",
    ):
        assert not (STATIC / name).exists(), name
    # Yang dipakai tetap ada.
    for name in ("card_backup.png", "hero-portrait.png", "favicon.ico",
                 "chart.min.js"):
        assert (STATIC / name).exists(), name


# --------------------------------------------------- 3. Chart.js per halaman
def test_base_does_not_load_chartjs():
    base = _read(TEMPLATES / "base.html")
    assert "chart.min.js" not in base


def test_chartjs_loaded_on_activity_and_detail_only():
    for name in ("activity.html", "result.html"):
        block = _read(TEMPLATES / name)
        assert "chart.min.js" in block, name
        # charts.js harus setelah chart.min.js (library dulu, lalu init).
        assert block.index("chart.min.js") < block.index("js/charts.js"), name


def _client_with_history(tmp_path, monkeypatch):
    import json
    import sqlite3

    db_path = tmp_path / "phase-b.db"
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
            " VALUES ('req_000000000001', '2026-08-19T10:00:00', 'squat.mp4',"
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
    return client


def test_rendered_script_assets_per_page(tmp_path, monkeypatch):
    import re

    client = _client_with_history(tmp_path, monkeypatch)

    def scripts(body: str) -> list:
        return re.findall(r'src="([^"]+)"', body)

    home = scripts(client.get("/").get_data(as_text=True))
    assert any("vendor/embla-carousel.umd.min.js" in s for s in home)
    assert not any("chart.min.js" in s for s in home)
    assert any("js/site.js" in s for s in home)

    login = scripts(client.get("/login").get_data(as_text=True))
    assert not any("chart.min.js" in s for s in login)
    assert not any("embla" in s for s in login)
    assert any("js/site.js" in s for s in login)

    history = scripts(client.get("/history").get_data(as_text=True))
    assert any("chart.min.js" in s for s in history)
    assert any("js/charts.js" in s for s in history)

    detail = scripts(client.get("/result/req_000000000001").get_data(as_text=True))
    assert any("chart.min.js" in s for s in detail)
    assert any("js/charts.js" in s for s in detail)


# --------------------------------------------------- 4. Atribut/kode mati
def test_home_has_no_dead_data_text_attrs():
    html = _read(TEMPLATES / "home.html")
    assert "data-text-" not in html


def test_dead_translation_keys_removed():
    base = _read(TEMPLATES / "base.html")
    assert "chooseVideo" not in base
    # Kunci 'frames' digantikan atribut data-frames-id/en di home.html.
    assert "frames:" not in base


# ------------------------------------------------------- 5. Embla self-host
def test_embla_self_hosted():
    vendor = STATIC / "vendor" / "embla-carousel.umd.min.js"
    assert vendor.exists()
    assert "EmblaCarousel" in _read(vendor)

    home = _read(TEMPLATES / "home.html")
    assert "vendor/embla-carousel.umd.min.js" in home
    assert "cdn.jsdelivr.net" not in home

    # Fallback tetap ada: site.js cek global sebelum init carousel.
    js = _read(STATIC / "js" / "site.js")
    assert "typeof EmblaCarousel !== 'undefined'" in js
