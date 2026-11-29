"""Test katalog gerakan flat 26 di halaman Home (desain Gemini)."""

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


def test_home_catalog_matches_registry():
    items = app_flask._build_movement_list()

    assert len(items) == 26
    assert {item["slug"] for item in items} == set(_MOVEMENTS)

    for item in items:
        assert item["name_id"]
        assert item["name_en"]
        assert item["muscle_id"] and item["muscle_en"]
        assert item["image"].startswith("card_")
        assert item["angle_id"] and item["angle_en"]


def test_home_renders_flat_grid_of_26():
    client = app_flask.app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    body = response.get_data(as_text=True)

    assert len(re.findall(r'class="[^"]*movement-card', body)) == 26
    assert body.count("data-movement=") == 26

    for movement_id in _MOVEMENTS:
        assert f'data-movement="{movement_id}"' in body

    assert 'id="selectedMovement"' in body
    assert "gc-carousel" not in body
    assert "is-placeholder" not in body
    assert 'id="videoInput"' in body
    assert 'id="dropZone"' in body
    assert 'id="progress-wrapper"' in body
