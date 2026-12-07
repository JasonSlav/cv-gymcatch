"""Test katalog gerakan 8 grup di halaman Home (port referensi overhaul/Lovable)."""

import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_IMPORT_TMP = Path(tempfile.mkdtemp(prefix="gymcatch-home-test-"))
os.environ["GYMCATCH_DB_PATH"] = str(_IMPORT_TMP / "import.db")

import app_flask  # noqa: E402
from src.movements import _MOVEMENTS  # noqa: E402

STATIC_DIR = Path(__file__).resolve().parents[1] / "static"

REFERENCE_GROUPS = [
    ("chest", "Chest Muscles"),
    ("back", "Back Muscles"),
    ("shoulders", "Shoulders Muscles"),
    ("arms", "Arm Muscles"),
    ("abdominal", "Abdominal Muscles"),
    ("hip", "Hip Muscles"),
    ("thigh", "Thigh Muscles"),
    ("calf", "Calf Muscles"),
]


def test_home_groups_match_reference_and_registry():
    groups = app_flask._build_movement_groups_ui()

    assert [(g["id"], g["name"]) for g in groups] == REFERENCE_GROUPS

    for group in groups:
        assert group["image"] == f"anatomy-{group['id']}.png"
        assert (STATIC_DIR / group["image"]).is_file(), group["image"]

    exercises = [ex for g in groups for ex in g["exercises"]]
    slugs = [ex["slug"] for ex in exercises]
    # 38 config unik; 39 kartu karena diamond push-up tampil di 2 grup
    # (chest & arms — sesuai daftar referensi klien).
    assert len(slugs) == 39
    assert len(set(slugs)) == 38
    assert set(slugs) == set(_MOVEMENTS)

    for ex in exercises:
        assert ex["name_id"] and ex["name_en"]
        assert isinstance(ex["horizontal"], bool)

    # Setiap grup 5 kartu, kecuali thigh (4 — wall sit dihapus).
    for group in groups:
        expected = 4 if group["id"] == "thigh" else 5
        assert len(group["exercises"]) == expected, group["id"]

    calf = next(g for g in groups if g["id"] == "calf")
    calf_slugs = {ex["slug"] for ex in calf["exercises"]}
    assert calf_slugs == {
        "calf_raise", "calf_raise_single_leg", "seated_calf_raise",
        "calf_raise_step", "calf_raise_pulse",
    }


def test_home_renders_reference_layout():
    client = app_flask.app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    body = response.get_data(as_text=True)

    assert len(re.findall(r'class="movement-card"', body)) == 8
    assert 'id="selectedMovement"' in body
    assert 'class="carousel-viewport"' in body
    assert 'id="variation-dialog"' in body
    assert 'id="recording-guide"' in body
    assert 'id="groups-data"' in body

    anatomy_srcs = re.findall(r'<img class="anatomy-image" src="([^"]+)"', body)
    assert anatomy_srcs == [
        f"/static/anatomy-{gid}.png" for gid, _ in REFERENCE_GROUPS
    ]
    assert "muscle illustration" not in body

    data_match = re.search(
        r'<script id="groups-data" type="application/json">(.*?)</script>',
        body,
        flags=re.S,
    )
    assert data_match is not None
    rendered = json.loads(data_match.group(1))
    slugs = {ex["slug"] for g in rendered for ex in g["exercises"]}
    assert slugs == set(_MOVEMENTS)

    assert "/static/hero-section-photo.png" in body
    assert "/static/about-section-photo.png" in body
    assert "/static/surya.jpeg" in body
    assert "/static/fais.jpeg" in body
    assert "/static/ivan.jpeg" in body
    assert "/static/logo-koribantes.svg" in body
    assert "FITNESS" in body and "EDUCATION EXPERT" in body
    assert "about-photo" in body
    assert "team-grid" in body
