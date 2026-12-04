"""Fase D: audit akhir — header, i18n, form/backend, analisis, aset, print."""

import json
import os
import re
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_IMPORT_TMP = Path(tempfile.mkdtemp(prefix="gymcatch-phase-d-test-"))
os.environ["GYMCATCH_DB_PATH"] = str(_IMPORT_TMP / "import.db")

import app_flask  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

ROOT = Path(app_flask.__file__).parent
TEMPLATES = ROOT / "templates"
STATIC = ROOT / "static"

FORM_TOKEN_RE = re.compile(r'name="csrf_token" value="([^"]+)"')
META_TOKEN_RE = re.compile(r'name="csrf-token" content="([^"]+)"')


def _make_client(tmp_path, monkeypatch, authenticated=False, password=None):
    tmp_path = Path(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)
    db_path = tmp_path / "phase-d.db"
    output_dir = tmp_path / "output"
    output_dir.mkdir(exist_ok=True)
    app_flask.init_db(db_path)
    conn = sqlite3.connect(db_path)
    try:
        pw_hash = generate_password_hash(password or "secret123")
        conn.execute(
            "INSERT INTO users (id, username, password_hash, full_name, email)"
            " VALUES (1, 'tester', ?, 'Tester Lama', 'tester@example.com')",
            (pw_hash,),
        )
        (output_dir / "req_000000000001").mkdir(parents=True, exist_ok=True)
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

    monkeypatch.setattr(app_flask, "DB_PATH", db_path)
    monkeypatch.setattr(app_flask, "OUTPUT_DIR", output_dir)
    app_flask.app.config["TESTING"] = True

    client = app_flask.app.test_client()
    if authenticated:
        with client.session_transaction() as session:
            session["_user_id"] = "1"
            session["_fresh"] = True
    return client, output_dir


def _form_token(client, path):
    body = client.get(path).get_data(as_text=True)
    match = FORM_TOKEN_RE.search(body)
    assert match is not None, f"csrf token tidak ada di {path}"
    return match.group(1)


# =========================================== 1. Header guest vs authenticated
def test_guest_sees_masuk_not_profil(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch)
    nav = client.get("/").get_data(as_text=True).split("</nav>")[0]
    assert 'href="/login"' in nav
    assert "Masuk" in nav
    assert 'href="/profile"' not in nav
    assert "Profil" not in nav


def test_authenticated_sees_profil_not_masuk(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=True)
    nav = client.get("/history").get_data(as_text=True).split("</nav>")[0]
    assert 'href="/profile"' in nav
    assert "Profil" in nav
    assert 'href="/login"' not in nav
    assert "Masuk" not in nav


def test_authenticated_account_menu_has_logout(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=True)
    nav = client.get("/history").get_data(as_text=True).split("</nav>")[0]

    assert 'class="account-trigger"' in nav
    assert 'class="account-name">tester</span>' in nav
    assert "data-account-menu" in nav
    assert 'action="/logout"' in nav
    assert 'name="csrf_token"' in nav
    assert 'data-id="Keluar" data-en="Logout"' in nav


def test_nav_active_state_per_page(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=True)

    def nav_of(path):
        return client.get(path).get_data(as_text=True).split("</nav>")[0]

    home = nav_of("/")
    assert 'class="nav-link active" href="/"' in home
    assert 'class="nav-link active" href="/history"' not in home

    hist = nav_of("/history")
    assert 'class="nav-link active" href="/history"' in hist

    detail = nav_of("/result/req_000000000001")
    assert 'class="nav-link active" href="/history"' in detail

    prof = nav_of("/profile")
    assert 'class="nav-link active" href="/profile"' in prof

    guest, _ = _make_client(tmp_path / "guest", monkeypatch)
    login_nav = guest.get("/login").get_data(as_text=True).split("</nav>")[0]
    assert 'class="nav-link active" href="/login"' in login_nav


# ================================================================ 2. Audit i18n
TAG_RE = re.compile(r"<[a-zA-Z][^>]*>")


def _unpaired_data_attrs(src: str) -> list:
    bad = []
    for m in TAG_RE.finditer(src):
        tag = m.group(0)
        if ("data-id=" in tag) != ("data-en=" in tag):
            bad.append(tag[:80])
    return bad


def test_templates_have_paired_data_id_data_en():
    for f in sorted(TEMPLATES.glob("*.html")):
        src = f.read_text(encoding="utf-8")
        assert _unpaired_data_attrs(src) == [], f.name


def test_rendered_pages_have_paired_data_attrs(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=True)
    pages = ["/", "/login", "/register", "/forgot-password",
             "/history", "/result/req_000000000001", "/profile"]
    for path in pages:
        body = client.get(path).get_data(as_text=True)
        assert _unpaired_data_attrs(body) == [], path


def test_home_dynamic_buttons_have_i18n_pairs():
    src = (TEMPLATES / "home.html").read_text(encoding="utf-8")
    assert 'data-id="Batal" data-en="Cancel"' in src
    assert 'data-id="Konfirmasi Pilihan" data-en="Confirm Selection"' in src
    assert 'data-id="Pilih file" data-en="Select files"' in src
    assert 'data-id="Analisis Video Ini" data-en="Analyze This Video"' in src
    assert 'id="preview-container"' in src
    assert 'id="btn-cancel-preview"' in src
    assert 'data-en="Or browse max 4 MB*"' in src
    assert 'data-en="Optimal Recording Guide"' in src


def test_home_muscle_cards_select_only_via_button():
    js = (STATIC / "js" / "site.js").read_text(encoding="utf-8")
    assert "document.querySelectorAll('.movement-card')" not in js
    assert "btn.addEventListener('click', () => openVariation(btn.dataset.selectGroup))" in js


def test_translation_dict_covers_server_error_keys():
    base = (TEMPLATES / "base.html").read_text(encoding="utf-8")
    for key in ("err_no_video", "err_bad_format", "err_bad_movement",
                "err_too_large", "err_csrf", "err_pipeline_error",
                "err_server_error"):
        assert base.count(key) == 2, key  # id + en


def test_bad_movement_key_used_in_sitejs_mapping():
    # site.js memetakan error_key -> T['err_' + key], jadi kunci harus konsisten.
    js = (STATIC / "js" / "site.js").read_text(encoding="utf-8")
    assert "'err_' + key" in js


# ======================================================= 3. Form & backend
def test_login_flow(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch)

    token = _form_token(client, "/login")
    wrong = client.post("/login", data={"username": "tester",
                                        "password": "salah", "csrf_token": token})
    assert wrong.status_code == 200
    assert "bad_credentials" in wrong.get_data(as_text=True)

    token = _form_token(client, "/login")
    ok = client.post("/login", data={"username": "tester",
                                     "password": "secret123", "csrf_token": token})
    assert ok.status_code == 302
    assert ok.headers["Location"].endswith("/")


def test_login_requires_csrf(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch)
    rejected = client.post("/login", data={"username": "tester",
                                           "password": "secret123"})
    assert rejected.status_code == 400


def test_register_flow(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch)
    db_path = Path(tmp_path) / "phase-d.db"

    token = _form_token(client, "/register")
    ok = client.post("/register", data={
        "username": "baru", "email": "baru@example.com",
        "password": "pass1234", "csrf_token": token,
    })
    assert ok.status_code == 302

    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            "SELECT username, email FROM users WHERE username = 'baru'"
        ).fetchone()
    finally:
        conn.close()
    assert row == ("baru", "baru@example.com")

    # Duplikat username / email / password pendek ditolak.
    client2, _ = _make_client(tmp_path / "dup", monkeypatch)
    token = _form_token(client2, "/register")
    dup = client2.post("/register", data={
        "username": "tester", "email": "lain@example.com",
        "password": "pass1234", "csrf_token": token,
    })
    assert "username_taken" in dup.get_data(as_text=True)

    token = _form_token(client2, "/register")
    dup_mail = client2.post("/register", data={
        "username": "lain", "email": "tester@example.com",
        "password": "pass1234", "csrf_token": token,
    })
    assert "email_taken" in dup_mail.get_data(as_text=True)

    token = _form_token(client2, "/register")
    short = client2.post("/register", data={
        "username": "lain", "email": "lain@example.com",
        "password": "abc", "csrf_token": token,
    })
    assert "password_short" in short.get_data(as_text=True)


def test_forgot_and_reset_flow(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch)
    db_path = Path(tmp_path) / "phase-d.db"

    # Email tak dikenal → flash error (redirect lalu render).
    token = _form_token(client, "/forgot-password")
    unknown = client.post("/forgot-password",
                          data={"email": "hantu@example.com", "csrf_token": token},
                          follow_redirects=True)
    assert "Email tidak ditemukan." in unknown.get_data(as_text=True)

    # Email dikenal → halaman reset dengan token.
    token = _form_token(client, "/forgot-password")
    page = client.post("/forgot-password",
                       data={"email": "tester@example.com", "csrf_token": token})
    body = page.get_data(as_text=True)
    token_match = re.search(r'name="token" value="([^"]+)"', body)
    assert token_match is not None

    # Konfirmasi tidak cocok → error.
    csrf = FORM_TOKEN_RE.search(body).group(1)
    mismatch = client.post("/reset-password", data={
        "token": token_match.group(1), "new_password": "newpass123",
        "confirm_password": "beda123", "csrf_token": csrf,
    })
    assert "Konfirmasi password tidak cocok." in mismatch.get_data(as_text=True)

    # Cocok → redirect ke login, password lama tidak berlaku.
    token = _form_token(client, "/forgot-password")
    page = client.post("/forgot-password",
                       data={"email": "tester@example.com", "csrf_token": token})
    body = page.get_data(as_text=True)
    token_match = re.search(r'name="token" value="([^"]+)"', body)
    csrf = FORM_TOKEN_RE.search(body).group(1)
    done = client.post("/reset-password", data={
        "token": token_match.group(1), "new_password": "newpass123",
        "confirm_password": "newpass123", "csrf_token": csrf,
    })
    assert done.status_code == 302

    token = _form_token(client, "/login")
    old_pw = client.post("/login", data={"username": "tester",
                                         "password": "secret123",
                                         "csrf_token": token})
    assert "bad_credentials" in old_pw.get_data(as_text=True)

    token = _form_token(client, "/login")
    new_pw = client.post("/login", data={"username": "tester",
                                         "password": "newpass123",
                                         "csrf_token": token})
    assert new_pw.status_code == 302


def test_profile_update_contract(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=True)
    db_path = Path(tmp_path) / "phase-d.db"

    # Nama + job title + email diperbarui.
    token = _form_token(client, "/profile")
    resp = client.post("/profile/update", data={
        "first_name": "Surya", "last_name": "Adi", "job_title": "Coach",
        "email": "surya@example.com", "old_password": "", "new_password": "",
        "csrf_token": token,
    })
    assert resp.status_code == 302
    conn = sqlite3.connect(db_path)
    try:
        row = conn.execute(
            "SELECT first_name, last_name, job_title, email, full_name"
            " FROM users WHERE id = 1"
        ).fetchone()
    finally:
        conn.close()
    assert row == ("Surya", "Adi", "Coach", "surya@example.com", "Surya Adi")

    # Ganti password dengan password lama salah → ditolak.
    token = _form_token(client, "/profile")
    resp = client.post("/profile/update", data={
        "first_name": "Surya", "last_name": "Adi", "job_title": "Coach",
        "email": "surya@example.com", "old_password": "ngasal",
        "new_password": "rahasia2", "csrf_token": token,
    })
    body = client.get("/profile").get_data(as_text=True)
    assert resp.status_code == 302
    conn = sqlite3.connect(db_path)
    try:
        pw = conn.execute(
            "SELECT password_hash FROM users WHERE id = 1"
        ).fetchone()[0]
    finally:
        conn.close()
    from werkzeug.security import check_password_hash

    assert check_password_hash(pw, "secret123")  # belum berubah

    # Password lama benar → password berubah.
    token = _form_token(client, "/profile")
    client.post("/profile/update", data={
        "first_name": "Surya", "last_name": "Adi", "job_title": "Coach",
        "email": "surya@example.com", "old_password": "secret123",
        "new_password": "rahasia2", "csrf_token": token,
    })
    conn = sqlite3.connect(db_path)
    try:
        pw = conn.execute(
            "SELECT password_hash FROM users WHERE id = 1"
        ).fetchone()[0]
    finally:
        conn.close()
    assert check_password_hash(pw, "rahasia2")


def test_profile_update_rejects_duplicate_email(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=True)
    db_path = Path(tmp_path) / "phase-d.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO users (id, username, password_hash, full_name, email)"
            " VALUES (2, 'lain', 'x', 'Lain', 'taken@example.com')"
        )
        conn.commit()
    finally:
        conn.close()

    token = _form_token(client, "/profile")
    resp = client.post("/profile/update", data={
        "first_name": "A", "last_name": "B", "job_title": "",
        "email": "taken@example.com", "old_password": "", "new_password": "",
        "csrf_token": token,
    }, follow_redirects=True)
    assert "Email sudah dipakai." in resp.get_data(as_text=True)


# ================================================= 4. Respons analisis
def test_all_registry_slugs_valid_and_counted():
    groups = app_flask._build_movement_groups_ui()
    slugs = [ex["slug"] for g in groups for ex in g["exercises"]]
    # 38 config unik; 39 kartu (diamond di 2 grup; wall sit dihapus).
    assert len(slugs) == 39
    assert len(set(slugs)) == 38
    for slug in slugs:
        cfg = app_flask.get_movement_config(slug)
        assert cfg is not None
    # Grup calf: 5 varian (hold diganti pulse).
    calf = next(g for g in groups if g["id"] == "calf")
    assert {ex["slug"] for ex in calf["exercises"]} == {
        "calf_raise", "calf_raise_single_leg", "seated_calf_raise",
        "calf_raise_step", "calf_raise_pulse",
    }
    # Thigh 4 kartu (wall sit dihapus).
    thigh = next(g for g in groups if g["id"] == "thigh")
    assert {ex["slug"] for ex in thigh["exercises"]} == {
        "squat_standard", "lunge", "reverse_lunge", "jump_squat",
    }


def test_analyze_rejects_unknown_movement(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=True)
    token = META_TOKEN_RE.search(
        client.get("/").get_data(as_text=True)
    ).group(1)

    def boom(**kwargs):  # tidak boleh dipanggil
        raise AssertionError("analyze_video dipanggil untuk gerakan tak dikenal")

    monkeypatch.setattr(app_flask, "analyze_video", boom)
    resp = client.post(
        "/analyze",
        data={"movement_type": "placeholder_x",
              "video": (__import__("io").BytesIO(b"x"), "v.mp4")},
        content_type="multipart/form-data",
        headers={"X-CSRFToken": token},
    )
    assert resp.status_code == 400
    assert resp.get_json()["error_key"] == "bad_movement"


def test_analyze_happy_path_job_id(tmp_path, monkeypatch):
    from types import SimpleNamespace

    client, output_dir = _make_client(tmp_path, monkeypatch, authenticated=True)
    token = META_TOKEN_RE.search(
        client.get("/").get_data(as_text=True)
    ).group(1)

    job_dir = output_dir / "req_cccccccccccc"
    job_dir.mkdir(parents=True, exist_ok=True)
    video = job_dir / "squat_annotated.webm"
    video.write_bytes(b"fake")
    side = SimpleNamespace(rep_count=1, rom=100.0, consistency=0.9, side="left")
    fake = SimpleNamespace(
        display_mode="both", left_analysis=side, right_analysis=side,
        score_side=None, metric_kind="reps", score=90.0, score_label="Baik",
        stability=95.0, duration_sec=5.0, movement_control=90.0,
        movement_control_details={"score": 90.0}, movement_type="squat_standard",
        exercise_type="dynamic", feedback_list=[], process_sec=0.5,
        sample_frames=[], plot_path=None, left_angles=[1.0], right_angles=[1.0],
        metric_details=None, annotated_video_path=video,
    )
    monkeypatch.setattr(app_flask, "analyze_video", lambda **kwargs: fake)

    resp = client.post(
        "/analyze",
        data={"job_id": "req_dddddddddddd", "movement_type": "squat_standard",
              "video": (__import__("io").BytesIO(b"x"), "v.mp4")},
        content_type="multipart/form-data",
        headers={"X-CSRFToken": token},
    )
    assert resp.status_code == 200
    assert resp.get_json()["job_id"] == "req_cccccccccccc"


# ====================================================== 5. Audit aset
def test_static_references_exist():
    url_re = re.compile(r"filename='([^']+)'")
    for f in sorted(TEMPLATES.glob("*.html")):
        for name in url_re.findall(f.read_text(encoding="utf-8")):
            assert (STATIC / name).exists(), f"{f.name}: {name}"


def test_css_font_urls_exist():
    css = (STATIC / "css" / "site.css").read_text(encoding="utf-8")
    for url in re.findall(r'url\("(/static/[^"]+)"\)', css):
        rel = url[len("/static/"):]
        assert (STATIC / rel).exists(), url


def test_rendered_static_assets_resolve(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=True)
    pages = ["/", "/login", "/register", "/forgot-password",
             "/history", "/result/req_000000000001", "/profile"]
    seen = set()
    for path in pages:
        body = client.get(path).get_data(as_text=True)
        for url in re.findall(r'(?:src|href)="(/static/[^"]+)"', body):
            if url in seen:
                continue
            seen.add(url)
            assert client.get(url).status_code == 200, url
    # Halaman inti memuat stylesheet & site.js.
    assert any("css/site.css" in u for u in seen)
    assert any("js/site.js" in u for u in seen)


def test_chartjs_only_on_activity_and_detail_templates():
    loaders = []
    for f in sorted(TEMPLATES.glob("*.html")):
        if "chart.min.js" in f.read_text(encoding="utf-8"):
            loaders.append(f.name)
    assert sorted(loaders) == ["activity.html", "result.html"]


def test_embla_local_with_fallback():
    home = (TEMPLATES / "home.html").read_text(encoding="utf-8")
    assert "vendor/embla-carousel.umd.min.js" in home
    assert "cdn.jsdelivr.net" not in home
    assert (STATIC / "vendor" / "embla-carousel.umd.min.js").exists()
    js = (STATIC / "js" / "site.js").read_text(encoding="utf-8")
    assert "typeof EmblaCarousel !== 'undefined'" in js


# ===================================================== 6. Audit print
def test_result_print_elements(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=True)
    body = client.get("/result/req_000000000001").get_data(as_text=True)
    assert 'class="print-header"' in body
    assert 'id="print-date"' in body
    assert 'id="btn-print"' in body
    assert 'data-id="Dicetak pada:"' in body


def test_print_css_rules():
    css = (STATIC / "css" / "site.css").read_text(encoding="utf-8")
    print_block = css[css.find("@media print"):]
    assert ".print-header {\n    display: block !important;" in print_block
    assert ".site-header," in print_block
    assert ".site-footer," in print_block
    assert "display: none !important;" in print_block


# ================================================= 7. Sweep route render
def test_all_get_routes_render(tmp_path, monkeypatch):
    client, _ = _make_client(tmp_path, monkeypatch, authenticated=True)
    for path in ("/", "/login", "/register", "/forgot-password",
                 "/history", "/result/req_000000000001", "/profile"):
        resp = client.get(path)
        assert resp.status_code == 200, path

    # Guest dialihkan dari halaman privat.
    guest, _ = _make_client(tmp_path / "guest", monkeypatch)
    for path in ("/history", "/profile", "/result/req_000000000001"):
        resp = guest.get(path)
        assert resp.status_code == 302, path

    # job_id tak valid → 404, bukan 500.
    resp = client.get("/result/req_tidakvalid!!!")
    assert resp.status_code == 404
