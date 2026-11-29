"""Test katalog gerakan 8 grup di halaman Home."""

import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_IMPORT_TMP = Path(tempfile.mkdtemp(prefix="gymcatch-home-test-"))
os.environ["GYMCATCH_DB_PATH"] = str(_IMPORT_TMP / "import.db")

import app_flask  # noqa: E402
from src.movements import _MOVEMENTS, get_movement_config  # noqa: E402


def test_home_catalog_matches_registry():
    groups = app_flask._build_movement_groups()
    available = [movement for group in groups for movement in group["available"]]
    placeholders = [
        placeholder for group in groups for placeholder in group["placeholders"]
    ]

    assert len(groups) == 8
    assert [group["key"] for group in groups] == [
        "chest",
        "back",
        "shoulders",
        "arms",
        "core",
        "glutes",
        "quads",
        "calves",
    ]
    assert len(available) == 26
    assert len(placeholders) == 22
    assert {movement["id"] for movement in available} == set(_MOVEMENTS)

    for movement in available:
        config = get_movement_config(movement["id"])
        assert movement["status"] == (config.calibration_status or "")

    calves = next(group for group in groups if group["key"] == "calves")
    assert calves["available"] == []
    assert len(calves["placeholders"]) == 5


def test_home_renders_catalog_and_placeholders():
    client = app_flask.app.test_client()
    body = client.get("/").get_data(as_text=True)

    assert client.get("/").status_code == 200
    assert body.count('class="movement-card gc-slide') == 8
    assert len(re.findall(r'<button[^>]*class="gc-carousel-dot', body)) == 8
    assert body.count("data-movement=") == 26
    assert body.count('class="movement-option is-placeholder"') == 22

    for movement_id in _MOVEMENTS:
        assert f'data-movement="{movement_id}"' in body

    placeholder_blocks = re.findall(
        r'<button[^>]*class="movement-option is-placeholder".*?</button>',
        body,
        flags=re.S,
    )
    assert len(placeholder_blocks) == 22
    assert all("data-movement" not in block for block in placeholder_blocks)

    assert 'data-empty="true"' in body
    assert "Belum ada data kalibrasi" in body
    assert "Terverifikasi" in body
    assert "Grup berdasarkan fokus utama gerakan" in body
