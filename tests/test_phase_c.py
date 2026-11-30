"""Fase C: aksesibilitas (label form, modal trap, semantik, FOUC, aria)."""

import os
import re
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_IMPORT_TMP = Path(tempfile.mkdtemp(prefix="gymcatch-phase-c-test-"))
os.environ["GYMCATCH_DB_PATH"] = str(_IMPORT_TMP / "import.db")

import app_flask  # noqa: E402

ROOT = Path(app_flask.__file__).parent
TEMPLATES = ROOT / "templates"
STATIC = ROOT / "static"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _client(tmp_path, monkeypatch, with_history=False):
    db_path = tmp_path / "phase-c.db"
    output_dir = tmp_path / "output"
    output_dir.mkdir(exist_ok=True)
    app_flask.init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO users (id, username, password_hash, full_name, email)"
            " VALUES (1, 'tester', 'x', 'Test User', 'tester@example.com')"
        )
        if with_history:
            import json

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


# ------------------------------------------------------------- 1. Label form
INPUT_RE = re.compile(
    r'<input[^>]*type="(text|password|email)"[^>]*id="([^"]+)"[^>]*>'
)
LABEL_FOR_RE = re.compile(r'<label[^>]*for="([^"]+)"')


def _check_labels(body: str):
    ids = INPUT_RE.findall(body)
    assert ids, "halaman tanpa input berlabel"
    id_names = {i for _, i in ids}
    for_names = LABEL_FOR_RE.findall(body)
    # Semua input text/password/email punya label for yang cocok.
    assert id_names <= set(for_names), f"label kurang: {id_names - set(for_names)}"
    # for menunjuk id yang benar-benar ada; tidak ada id ganda untuk input.
    assert set(for_names) <= id_names, f"for menunjuk id tak ada: {set(for_names) - id_names}"
    assert len(id_names) == len(ids), "id input ganda"


def test_labels_login(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _check_labels(client.get("/login").get_data(as_text=True))


def test_labels_register(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _check_labels(client.get("/register").get_data(as_text=True))


def test_labels_forgot_password(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _check_labels(client.get("/forgot-password").get_data(as_text=True))


def test_labels_profile(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    _check_labels(client.get("/profile").get_data(as_text=True))


def test_labels_reset_password(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    # Halaman reset butuh token valid; uji template secara langsung.
    src = _read(TEMPLATES / "reset_password.html")
    assert 'for="new_password"' in src and 'id="new_password"' in src
    assert 'for="confirm_password"' in src and 'id="confirm_password"' in src


def test_activity_search_and_rename_have_labels(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch, with_history=True)
    body = client.get("/history").get_data(as_text=True)
    assert '<label class="sr-only" for="activitySearch"' in body
    assert '<label class="sr-only" for="rename-input"' in body


# ------------------------------------------------------- 2. Modal aksesibel
def test_all_modal_panels_have_dialog_semantics():
    expected = {
        "base.html": [("contact-modal", "contact-title")],
        "home.html": [("variation-dialog", "variation-title")],
        "activity.html": [("confirm-modal", "confirm-title"), ("rename-modal", "rename-title")],
    }
    for name, panels in expected.items():
        src = _read(TEMPLATES / name)
        for modal_id, title_id in panels:
            # Panel sekitar modal_id memuat role dialog + aria-modal + label.
            idx = src.find(f'id="{modal_id}"')
            chunk = src[idx: idx + 700]
            assert 'role="dialog"' in chunk, f"{name}:{modal_id}"
            assert 'aria-modal="true"' in chunk, f"{name}:{modal_id}"
            assert f'aria-labelledby="{title_id}"' in chunk, f"{name}:{modal_id}"


def test_modal_focus_trap_and_restore_in_sitejs():
    js = _read(STATIC / "js" / "site.js")
    assert "activeModal" in js
    assert "e.key === 'Escape'" in js
    assert "e.key !== 'Tab'" in js          # trap Tab/Shift+Tab
    assert "e.shiftKey" in js
    assert "_lastTrigger" in js             # fokus kembali ke pemicu
    assert "target.focus()" in js           # fokus masuk modal saat dibuka
    # Modal aktif ditandai; body scroll dikunci.
    assert "document.body.style.overflow = 'hidden'" in js


def test_only_one_escape_handler():
    js = _read(STATIC / "js" / "site.js")
    assert js.count("'Escape'") == 1


# ------------------------------------------- 3. Semantik tanpa nested-focus
def test_movement_card_not_focusable():
    src = _read(TEMPLATES / "home.html")
    for match in re.findall(r'<article class="movement-card"[^>]*>', src):
        assert "tabindex" not in match


def test_activity_card_not_focusable_name_is_link(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch, with_history=True)
    body = client.get("/history").get_data(as_text=True)
    card = body[body.find('class="activity-card"'):]
    assert "tabindex" not in card[:200]
    assert '<a class="activity-name" href="/result/req_000000000001">' in body


def test_no_card_keydown_handlers_in_sitejs():
    js = _read(STATIC / "js" / "site.js")
    assert "movement-card" in js
    # Handler keydown kartu dihapus; navigasi keyboard via tombol/tautan.
    assert ".movement-card').forEach(card" in js
    assert "activity-card[data-href]" in js
    assert "card.addEventListener('keydown'" not in js


# ------------------------------------------------------------- 4. FOUC i18n
def test_early_lang_script_before_stylesheet():
    base = _read(TEMPLATES / "base.html")
    head = base.split("</head>")[0]
    script_idx = head.find("gc-lang")
    css_idx = head.find("css/site.css")
    assert 0 < script_idx < css_idx
    assert "data-i18n-pending" in head
    assert "document.documentElement.lang = 'en'" in head


def test_fouc_css_has_js_failure_fallback():
    css = _read(STATIC / "css" / "site.css")
    assert "html[data-i18n-pending] body" in css
    assert "gc-i18n-reveal" in css  # animasi fallback menampilkan halaman


def test_sitejs_clears_pending_flag():
    js = _read(STATIC / "js" / "site.js")
    assert "removeAttribute('data-i18n-pending')" in js


# ------------------------------------------------- 5. Aria label & state
def test_aria_labels_translatable():
    base = _read(TEMPLATES / "base.html")
    assert 'data-aria-id="Tutup"' in base
    home = _read(TEMPLATES / "home.html")
    assert 'data-aria-id="Hapus video"' in home
    activity = _read(TEMPLATES / "activity.html")
    assert 'data-aria-id="Ganti nama"' in activity
    assert 'data-aria-id="Hapus"' in activity
    js = _read(STATIC / "js" / "site.js")
    assert "[data-aria-id]" in js


def test_lang_buttons_expose_pressed_state():
    base = _read(TEMPLATES / "base.html")
    assert 'data-lang="id" aria-pressed="true"' in base
    assert 'data-lang="en" aria-pressed="false"' in base
    js = _read(STATIC / "js" / "site.js")
    assert "aria-pressed" in js


def test_global_focus_visible_style():
    css = _read(STATIC / "css" / "site.css")
    assert ":focus-visible" in css
    assert "outline: 2px solid var(--primary)" in css


def test_decorative_search_icon_hidden():
    activity = _read(TEMPLATES / "activity.html")
    assert 'aria-hidden="true"' in activity
