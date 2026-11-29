"""Test metrik non-repetisi P1: hold, sequence, dan integrasi pipeline."""

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import pipeline  # noqa: E402
from src.metrics import (  # noqa: E402
    METRIC_SCHEMA_VERSION,
    measure_hold,
    measure_position_sequence,
)
from src.movements import get_movement_config  # noqa: E402


FPS = 30.0


def _ts(n):
    return [i / FPS for i in range(n)]


# --- measure_hold ---

def test_measure_hold_plateau():
    angles = [20.0] * 5 + [120.0] * 60 + [20.0] * 5
    result = measure_hold(angles, _ts(len(angles)), up_threshold=115.0)
    # Smoothing window 5 memangkas tepi plateau ~2 frame di tiap sisi.
    assert result["hold_sec"] == pytest.approx(1.83, abs=0.15)
    assert result["hold_total_sec"] == pytest.approx(1.83, abs=0.15)
    assert len(result["hold_segments"]) == 1


def test_measure_hold_ignores_short_hold():
    angles = [20.0] * 5 + [120.0] * 10 + [20.0] * 5
    result = measure_hold(angles, _ts(len(angles)), up_threshold=115.0)
    assert result["hold_sec"] is None
    assert result["hold_segments"] == []


def test_measure_hold_hysteresis_keeps_noise():
    # Turun ke 112 (di atas exit 110) tidak memotong hold.
    angles = [20.0] * 5 + [120.0] * 30 + [112.0] * 10 + [120.0] * 30 + [20.0] * 5
    result = measure_hold(angles, _ts(len(angles)), up_threshold=115.0, hysteresis=5.0)
    assert result["hold_sec"] is not None
    assert result["hold_sec"] > 2.0
    assert len(result["hold_segments"]) == 1


def test_measure_hold_two_segments_reports_longest():
    angles = (
        [20.0] * 5 + [120.0] * 45 + [20.0] * 10 + [120.0] * 60 + [20.0] * 5
    )
    result = measure_hold(angles, _ts(len(angles)), up_threshold=115.0)
    assert len(result["hold_segments"]) == 2
    assert result["hold_sec"] == pytest.approx(1.83, abs=0.15)
    assert result["hold_total_sec"] == pytest.approx(3.17, abs=0.2)


def test_measure_hold_timestamp_mismatch_returns_none_hold():
    angles = [20.0] * 5 + [120.0] * 30 + [20.0] * 5
    result = measure_hold(angles, [0.0, 1.0], up_threshold=115.0)
    assert result["hold_sec"] is None


def test_measure_hold_no_hold():
    result = measure_hold([20.0] * 30, _ts(30), up_threshold=115.0)
    assert result["hold_sec"] is None


# --- measure_position_sequence ---

def test_measure_sequence_uncalibrated_without_bands():
    result = measure_position_sequence([100.0] * 30, _ts(30), bands=None)
    assert result["status"] == "uncalibrated"
    assert result["positions"] == []
    assert result["sequence_complete"] is None


def test_measure_sequence_detects_ordered_bands():
    bands = (("Y", 140.0, 180.0), ("T", 100.0, 139.0), ("W", 40.0, 99.0))
    angles = [160.0] * 20 + [120.0] * 20 + [70.0] * 20
    result = measure_position_sequence(angles, _ts(len(angles)), bands=bands)
    assert result["status"] == "ok"
    assert result["positions"] == ["Y", "T", "W"]
    assert result["sequence_complete"] is True


def test_measure_sequence_incomplete_when_order_wrong():
    bands = (("Y", 140.0, 180.0), ("T", 100.0, 139.0), ("W", 40.0, 99.0))
    angles = [70.0] * 20 + [120.0] * 20 + [160.0] * 20
    result = measure_position_sequence(angles, _ts(len(angles)), bands=bands)
    assert result["status"] == "incomplete"
    assert result["positions"] == ["W", "T", "Y"]
    assert result["sequence_complete"] is False


# --- Config contracts ---

def test_metric_kind_defaults_and_configs():
    assert get_movement_config("squat_standard").metric_kind == "reps"
    assert get_movement_config("bird_dog").metric_kind == "pairs"
    assert get_movement_config("wall_walk_hold").metric_kind == "hold"
    assert get_movement_config("prone_ytw").metric_kind == "sequence"
    assert get_movement_config("arm_circle").metric_kind == "revolutions"


def test_wall_walk_target_not_changed():
    config = get_movement_config("wall_walk_hold")
    assert config.target_duration_sec == 0.0
    assert config.exercise_type == "dynamic"


# --- Pipeline integration (estimator & I/O dipalsukan) ---

class _FakeEstimator:
    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def detect(self, frame, timestamp_ms):
        return SimpleNamespace(detected=True, landmarks=[None] * 33)


class _FakeWriter:
    def __init__(self, *args, **kwargs):
        pass

    def isOpened(self):
        return True

    def write(self, frame):
        pass

    def release(self):
        pass


def _run_pipeline(monkeypatch, tmp_path, movement_type, left, right):
    n = len(left)
    counter = {"i": 0}

    def fake_angle(*args, **kwargs):
        idx = counter["i"]
        counter["i"] += 1
        frame_idx = idx // 2
        series = left if idx % 2 == 0 else right
        return series[frame_idx] if frame_idx < len(series) else None

    monkeypatch.setattr(
        pipeline,
        "read_meta",
        lambda path: SimpleNamespace(
            width=640, height=480, rotation=0, fps=FPS, frame_count=n
        ),
    )
    monkeypatch.setattr(pipeline, "PoseEstimator", _FakeEstimator)
    monkeypatch.setattr(
        pipeline,
        "iter_frames_timestamped",
        lambda path, rotate=0: (
            (i, np.zeros((8, 8, 3), dtype=np.uint8), int(i * 1000 / FPS))
            for i in range(n)
        ),
    )
    monkeypatch.setattr(pipeline, "angle_from_landmarks", fake_angle)
    monkeypatch.setattr(pipeline, "draw_pose_on_frame", lambda *a, **k: None)
    monkeypatch.setattr(pipeline, "draw_angle_label", lambda *a, **k: None)
    monkeypatch.setattr(pipeline, "extract_sample_frames", lambda *a, **k: [])
    monkeypatch.setattr(pipeline, "plot_angle_series", lambda *a, **k: None)
    monkeypatch.setattr(pipeline.cv2, "VideoWriter", _FakeWriter)
    monkeypatch.setattr(pipeline, "compute_stability_proxy", lambda *a, **k: 90.0)

    return pipeline.analyze_video(
        video_path=tmp_path / "fake.mp4",
        model_path=tmp_path / "fake.task",
        output_dir=tmp_path / "out",
        movement_type=movement_type,
    )


def _oscillation(up, down, reps=3, half=12):
    curve = np.concatenate(
        [np.linspace(up, down, half), np.linspace(down, up, half)]
    )
    return np.concatenate([curve for _ in range(reps)]).tolist()


def test_pipeline_pairs_uses_limiting_side(monkeypatch, tmp_path):
    left = _oscillation(170.0, 110.0, reps=3)
    right = _oscillation(170.0, 110.0, reps=2)
    result = _run_pipeline(monkeypatch, tmp_path, "bird_dog", left, right)

    assert result.metric_kind == "pairs"
    assert result.metric_details["schema_version"] == METRIC_SCHEMA_VERSION
    assert result.metric_details["pairs"] == 2
    assert result.score_side == "kanan"
    assert result.score is not None


def test_pipeline_hold_has_no_score(monkeypatch, tmp_path):
    angles = [20.0] * 5 + [120.0] * 60 + [20.0] * 5
    result = _run_pipeline(monkeypatch, tmp_path, "wall_walk_hold", angles, angles)

    assert result.metric_kind == "hold"
    assert result.score is None
    assert result.score_label == "Tidak dinilai"
    assert result.metric_details["schema_version"] == METRIC_SCHEMA_VERSION
    assert result.metric_details["hold_sec"] > 1.5
    assert result.metric_details["target_sec"] is None


def test_pipeline_sequence_uncalibrated(monkeypatch, tmp_path):
    angles = _oscillation(170.0, 110.0, reps=1)
    result = _run_pipeline(monkeypatch, tmp_path, "prone_ytw", angles, angles)

    assert result.metric_kind == "sequence"
    assert result.score is None
    assert result.metric_details["status"] == "uncalibrated"
    assert result.metric_details["positions"] == []
    assert result.metric_details["sequence_complete"] is None


def test_pipeline_revolutions_direction_unknown(monkeypatch, tmp_path):
    angles = _oscillation(70.0, 55.0, reps=3)
    result = _run_pipeline(monkeypatch, tmp_path, "arm_circle", angles, angles)

    assert result.metric_kind == "revolutions"
    assert result.metric_details["direction"] == "unknown"
    assert result.metric_details["schema_version"] == METRIC_SCHEMA_VERSION
    assert result.metric_details["revolutions_left"] >= 1


def test_pipeline_legacy_reps_unchanged(monkeypatch, tmp_path):
    angles = _oscillation(175.0, 50.0, reps=3)
    result = _run_pipeline(monkeypatch, tmp_path, "squat_standard", angles, angles)

    assert result.metric_kind == "reps"
    assert result.metric_details is None
    assert result.score is not None
    assert result.score_side is None
