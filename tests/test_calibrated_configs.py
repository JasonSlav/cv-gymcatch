"""Test untuk 14 config baru hasil kalibrasi Fase A + plumbing hysteresis/smoothing.

Cakupan:
- Registry total 26 (12 legacy + 14 baru); reverse_plank ditunda (tidak ada).
- Threshold/hysteresis/smooth_window/rom_reference 14 config baru persis
  laporan kalibrasi (calibration/report/calibration_report.csv).
- Status kalibrasi per config (exact 9 termasuk Batch B2; non-exact 5).
- 12 config lama (termasuk 4 push-up) TIDAK berubah: threshold lama,
  hysteresis default 10°, tanpa calibration_status.
- Alur MovementConfig → analyze_side → count_reps meneruskan
  hysteresis & smooth_window; smoothing hanya sekali di count_reps().
"""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import src.pipeline as pipeline_module  # noqa: E402
from src.metrics import DEFAULT_SMOOTH_WINDOW, smooth_angles  # noqa: E402
from src.movements import _MOVEMENTS, get_movement_config  # noqa: E402
from src.movements.base import MovementConfig  # noqa: E402
from src.pipeline import (  # noqa: E402
    _analyze_side_from_config,
    analyze_side,
)


# --- data kunci dari calibration/report/calibration_report.csv (Fase A) ---

# name: (up, down, hysteresis, smooth_window, rom_reference, camera, status)
CALIBRATED_CONFIGS = {
    # New exact (7)
    "plank_downward_dog": (155.0, 105.0, 5.0, 5, 83.53, "side", "exact_match"),
    "pushup_incline": (160.0, 80.0, 5.0, 5, 120.08, "side", "exact_match"),
    "plank_up_down": (155.0, 90.0, 5.0, 5, 97.34, "side", "exact_match"),
    "bicep_curl_self_resisted": (125.0, 115.0, 5.0, 5, 46.54, "front", "exact_match"),
    "superman": (173.0, 168.0, 5.0, 5, 17.87, "side", "exact_match"),
    "pushup_triceps": (150.0, 125.0, 5.0, 5, 108.18, "side", "exact_match"),
    "wall_walk_hold": (115.0, 25.0, 5.0, 5, 118.65, "side", "exact_match"),
    # New non-exact (7)
    "arm_circle": (65.0, 60.0, 5.0, 5, 70.84, "front", "provisional"),
    "bird_dog": (150.0, 120.0, 5.0, 5, 68.64, "side", "needs_revalidation"),
    "pushup_close_grip": (155.0, 105.0, 5.0, 5, 86.2, "side", "exact_match"),
    "pushup_decline": (135.0, 90.0, 5.0, 5, 79.32, "side", "exact_match"),
    "shoulder_taps": (43.0, 36.0, 5.0, 5, 22.62, "front", "needs_trajectory_metric"),
    "reverse_snow_angel": (135.0, 125.0, 5.0, 5, 42.66, "front", "unstable"),
    "prone_ytw": (160.0, 75.0, 5.0, 5, 152.92, "front", "provisional"),
}

LEGACY_CONFIGS = {
    "squat_standard": (160.0, 100.0),
    "squat_sumo": (160.0, 110.0),
    "squat_plie": (160.0, 110.0),
    "pushup_standard": (150.0, 90.0),
    "pushup_wide": (150.0, 90.0),
    "pushup_diamond": (150.0, 80.0),
    "pushup_pike": (160.0, 80.0),
    "crunch_standard": (120.0, 40.0),
    "crunch_swimming": (150.0, 100.0),
    "crunch_bicycle": (120.0, 40.0),
    "back_up": (170.0, 160.0),
    "vsit_hold": (130.0, 90.0),
}

NEW_EXACT = [
    "plank_downward_dog",
    "pushup_incline",
    "plank_up_down",
    "bicep_curl_self_resisted",
    "superman",
    "pushup_triceps",
    "wall_walk_hold",
    # Batch B2 (n=2): naik kelas dari unstable -> exact_match.
    "pushup_close_grip",
    "pushup_decline",
]

DEFERRED = {"reverse_plank"}


# --- registry & scope ---

def test_registry_total_38_and_no_deferred():
    assert len(_MOVEMENTS) == 38
    for name in DEFERRED:
        assert name not in _MOVEMENTS


def test_all_14_calibrated_configs_registered():
    for name in CALIBRATED_CONFIGS:
        assert name in _MOVEMENTS, name


def test_fase_b_scope_counts():
    fase_b_scope = set(CALIBRATED_CONFIGS) | {
        "pushup_standard", "pushup_wide", "pushup_diamond", "pushup_pike",
    }
    assert len(fase_b_scope) == 18          # 14 baru + 4 legacy push-up
    # 7 exact Fase A + 2 exact Batch B2 (close_grip, decline).
    assert len(NEW_EXACT) == 9
    assert len(CALIBRATED_CONFIGS) - len(NEW_EXACT) == 5


# --- threshold & status config baru ---

@pytest.mark.parametrize("name", sorted(CALIBRATED_CONFIGS))
def test_calibrated_thresholds_and_params(name):
    up, down, hyst, smooth, rom_ref, camera, status = CALIBRATED_CONFIGS[name]
    config = get_movement_config(name)
    assert config.name == name
    assert config.up_threshold == pytest.approx(up)
    assert config.down_threshold == pytest.approx(down)
    assert config.up_threshold > config.down_threshold
    assert config.hysteresis == pytest.approx(hyst)
    assert config.smooth_window == smooth
    assert config.rom_reference == pytest.approx(rom_ref)
    assert config.camera_angle == camera


@pytest.mark.parametrize("name", sorted(CALIBRATED_CONFIGS))
def test_calibrated_calibration_status_and_note(name):
    _, _, _, _, _, _, status = CALIBRATED_CONFIGS[name]
    config = get_movement_config(name)
    assert config.calibration_status == status
    assert config.calibration_note
    assert config.calibration_note.strip() != ""


def test_new_exact_set_matches_plan():
    exact_names = sorted(
        name for name, values in CALIBRATED_CONFIGS.items()
        if values[-1] == "exact_match"
    )
    assert exact_names == sorted(NEW_EXACT)


def test_prone_ytw_is_provisional_not_exact():
    config = get_movement_config("prone_ytw")
    assert config.calibration_status == "provisional"
    assert "n=1" in config.calibration_note


def test_non_exact_configs_not_marked_exact():
    for name, values in CALIBRATED_CONFIGS.items():
        config = get_movement_config(name)
        if values[-1] != "exact_match":
            assert config.calibration_status != "exact_match", name


def test_all_new_configs_use_calibrated_h5_s5():
    for name in CALIBRATED_CONFIGS:
        config = get_movement_config(name)
        assert config.hysteresis == pytest.approx(5.0), name
        assert config.smooth_window == 5, name


def test_camera_side_vs_front_split_matches_calibration():
    side_new = {
        n for n, v in CALIBRATED_CONFIGS.items() if v[5] == "side"
    }
    front_new = {
        n for n, v in CALIBRATED_CONFIGS.items() if v[5] == "front"
    }
    assert side_new == {
        "bird_dog", "pushup_close_grip", "pushup_decline",
        "plank_downward_dog", "pushup_incline", "plank_up_down",
        "superman", "pushup_triceps", "wall_walk_hold",
    }
    assert front_new == {
        "arm_circle", "shoulder_taps", "prone_ytw",
        "reverse_snow_angel", "bicep_curl_self_resisted",
    }


# --- config lama TIDAK berubah (termasuk 4 push-up lama) ---

@pytest.mark.parametrize("name", sorted(LEGACY_CONFIGS))
def test_legacy_configs_thresholds_unchanged(name):
    up, down = LEGACY_CONFIGS[name]
    config = get_movement_config(name)
    assert config.up_threshold == pytest.approx(up)
    assert config.down_threshold == pytest.approx(down)
    assert config.rom_reference == pytest.approx(135.0) or name in (
        "back_up", "vsit_hold",
    )


def test_legacy_configs_keep_default_hysteresis_and_no_status():
    for name in LEGACY_CONFIGS:
        config = get_movement_config(name)
        # Perilaku lama: hysteresis default 10°, smooth_window default 5,
        # tanpa klaim status kalibrasi.
        assert config.hysteresis == pytest.approx(10.0), name
        assert config.smooth_window == DEFAULT_SMOOTH_WINDOW, name
        assert config.calibration_status is None, name
        assert config.calibration_note is None, name


def test_four_legacy_pushups_frozen():
    expected = {
        "pushup_standard": (150.0, 90.0, "front", 135.0),
        "pushup_wide": (150.0, 90.0, "front", 135.0),
        "pushup_diamond": (150.0, 80.0, "front", 135.0),
        "pushup_pike": (160.0, 80.0, "side", 135.0),
    }
    for name, (up, down, camera, rom_ref) in expected.items():
        config = get_movement_config(name)
        assert (
            config.up_threshold,
            config.down_threshold,
            config.camera_angle,
            config.rom_reference,
        ) == (pytest.approx(up), pytest.approx(down), camera, pytest.approx(rom_ref))
        assert config.hysteresis == pytest.approx(10.0)
        assert config.calibration_status is None


# --- plumbing: config → analyze_side → count_reps (hysteresis & smoothing) ---

def _rep_curve(up=165.0, down=80.0, half=20):
    return np.concatenate([
        np.linspace(up, down, half),
        np.linspace(down, up, half),
    ]).tolist()


class _CapturedCountReps:
    """Stub count_reps yang merekam argumen & mengembalikan hasil kosong."""

    def __init__(self):
        self.calls = []

    def __call__(self, angles, **kwargs):
        self.calls.append((angles, kwargs))
        return pipeline_module.RepCountResult(reps=[], final_state="UNKNOWN")


def test_config_hysteresis_and_smooth_window_forwarded_to_count_reps():
    """MovementConfig h5/s7 harus sampai ke count_reps lewat helper config."""
    captured = _CapturedCountReps()
    config = MovementConfig(
        name="dummy",
        joint_name="elbow",
        parent_idx=11,
        joint_idx=13,
        child_idx=15,
        right_parent_idx=12,
        right_joint_idx=14,
        right_child_idx=16,
        up_threshold=150.0,
        down_threshold=90.0,
        feedback_rules=None,
        hysteresis=5.0,
        smooth_window=7,
    )
    angles = _rep_curve()
    original = pipeline_module.count_reps
    pipeline_module.count_reps = captured
    try:
        _analyze_side_from_config(angles, "kiri", config)
    finally:
        pipeline_module.count_reps = original

    assert len(captured.calls) == 1
    received_angles, kwargs = captured.calls[0]
    assert received_angles is angles          # raw, bukan hasil smoothing
    assert kwargs["up_threshold"] == pytest.approx(150.0)
    assert kwargs["down_threshold"] == pytest.approx(90.0)
    assert kwargs["hysteresis"] == pytest.approx(5.0)
    assert kwargs["smooth_window"] == 7


def test_analyze_side_passes_raw_angles_and_params():
    """analyze_side meneruskan sudut mentah + hysteresis/smooth_window."""
    captured = _CapturedCountReps()
    angles = _rep_curve()
    original = pipeline_module.count_reps
    pipeline_module.count_reps = captured
    try:
        analyze_side(
            angles, "kiri", 150.0, 90.0,
            hysteresis=5.0, smooth_window=7,
        )
    finally:
        pipeline_module.count_reps = original

    assert len(captured.calls) == 1
    received_angles, kwargs = captured.calls[0]
    assert received_angles is angles          # tidak ada pre-smoothing
    assert kwargs["hysteresis"] == pytest.approx(5.0)
    assert kwargs["smooth_window"] == 7


def test_analyze_side_default_matches_legacy_behavior():
    """Tanpa param eksplisit: hysteresis default 10° (perilaku lama)."""
    captured = _CapturedCountReps()
    angles = _rep_curve()
    original = pipeline_module.count_reps
    pipeline_module.count_reps = captured
    try:
        analyze_side(angles, "kiri", 150.0, 90.0)
    finally:
        pipeline_module.count_reps = original

    _, kwargs = captured.calls[0]
    assert kwargs["hysteresis"] == pytest.approx(10.0)
    assert kwargs["smooth_window"] == 5


def test_count_reps_smooths_exactly_once(monkeypatch):
    """count_reps adalah SATU-SATUNYA titik smoothing pada jalur rep."""
    calls = {"n": 0}
    real_smooth = smooth_angles

    def counting_smooth(angles, window=DEFAULT_SMOOTH_WINDOW):
        calls["n"] += 1
        return real_smooth(angles, window=window)

    monkeypatch.setattr("src.metrics.smooth_angles", counting_smooth)
    from src.metrics import count_reps as real_count_reps

    angles = []
    for _ in range(2):
        angles.extend(np.linspace(170.0, 80.0, 24))
        angles.extend([80.0] * 4)
        angles.extend(np.linspace(80.0, 170.0, 24))
        angles.extend([170.0] * 12)
    result = real_count_reps(
        angles, up_threshold=150.0, down_threshold=90.0,
        hysteresis=5.0, smooth_window=5,
    )
    assert result.count >= 1
    assert calls["n"] == 1


def test_config_driven_counting_differs_from_legacy_hysteresis():
    """Alasan plumbing: h10 vs h5 memberi hasil beda pada sinyal sempit.

    Sinyal superman-like: ROM ~11° dengan gap threshold 5° — hysteresis 10
    memutus state machine, h5 menghitung rep.
    """
    # Puncak 175, lembah 166: gap 9°; hysteresis 5 memungkinkan, 10 tidak.
    angles = []
    for _ in range(1):
        angles.extend(np.linspace(175.0, 166.0, 24))
        angles.extend([166.0] * 4)
        angles.extend(np.linspace(166.0, 175.0, 24))
        angles.extend([175.0] * 12)

    config = MovementConfig(
        name="dummy",
        joint_name="hip",
        parent_idx=11,
        joint_idx=23,
        child_idx=25,
        right_parent_idx=12,
        right_joint_idx=24,
        right_child_idx=26,
        up_threshold=173.0,
        down_threshold=168.0,
        feedback_rules=None,
        hysteresis=5.0,
        smooth_window=5,
    )
    from_config = _analyze_side_from_config(angles, "kiri", config)
    legacy_default = analyze_side(angles, "kiri", 173.0, 168.0)

    assert from_config.rep_count == 1
    assert legacy_default.rep_count == 0      # h10 tidak bisa masuk BOTTOM


# --- end-to-end ringan tanpa video: config baru terhitung via analyze_side ---

def test_calibrated_config_rep_counting_via_config_path():
    """Threshold superman + h5/s5 dari config menghitung 3 rep sintetis."""
    config = get_movement_config("superman")
    angles = []
    for _ in range(3):
        angles.extend(np.linspace(175.0, 166.0, 24))
        angles.extend([166.0] * 4)
        angles.extend(np.linspace(166.0, 175.0, 24))
        angles.extend([175.0] * 12)

    left = _analyze_side_from_config(angles, "kiri", config)
    right = _analyze_side_from_config(angles, "kanan", config)
    assert left.rep_count == 3
    assert right.rep_count == 3
