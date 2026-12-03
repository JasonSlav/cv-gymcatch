"""
Kalibrasi threshold gerakan dari video di data/.

Alur:
1. Baca calibration/manifest.csv.
2. Ekstrak sudut sendi kiri/kanan per video (MediaPipe Pose).
3. Usulkan up/down threshold dari distribusi sudut.
4. Hitung repetisi kandidat, ROM, durasi, consistency.
5. Hasilkan plot kurva + contact sheet untuk review visual.
6. Tulis calibration_report.csv, calibration_summary.md, dan labels.csv.

Semua hasil bersifat PROVISIONAL (1 video per gerakan), bukan validasi klinis.

Jalankan dari root proyek:
    python calibrate_movements.py
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

import cv2
import numpy as np

import matplotlib

matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from src.geometry import calculate_angle
from src.metrics import (
    compute_consistency,
    count_reps,
    extract_rep_curves,
    smooth_angles,
)
from src.pose_estimator import PoseEstimator
from src.visualize import draw_pose_on_frame


ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = ROOT / "calibration" / "manifest.csv"
LABELS_PATH = ROOT / "calibration" / "labels.csv"
# Report (CSV + summary) tersimpan di calibration/report/ agar ikut
# di-versioning; artefak besar (series/curves/review) tetap di output/.
OUT_DIR = ROOT / "output" / "calibration"
SERIES_DIR = OUT_DIR / "series"
CURVES_DIR = OUT_DIR / "curves"
REVIEW_DIR = OUT_DIR / "review"
FRAMES_DIR = REVIEW_DIR / "frames"
REPORT_DIR = ROOT / "calibration" / "report"
REPORT_PATH = REPORT_DIR / "calibration_report.csv"
SUMMARY_PATH = REPORT_DIR / "calibration_summary.md"

TARGET_SAMPLE_FPS = 15.0
MIN_VISIBILITY = 0.5
SMOOTH_WINDOW = 5
HYSTERESIS = 10.0
THRESHOLD_MARGIN = 0.15
STATIC_BAND_DEG = 10.0
REVIEW_FRACTIONS = (0.10, 0.35, 0.60, 0.85)

# --- Grid search + validasi kualitas repetisi (Fase A) ---
GRID_SMOOTH_WINDOWS = (3, 5, 7)
GRID_HYSTERESIS = (5.0, 10.0, 15.0)
# Override per gerakan cepat: smoothing 5 meredam pulse/beat sempit dan
# membuat grid memilih jumlah rep jauh di bawah target. Gerakan lain tetap
# memakai default.
SMOOTH_WINDOW_OVERRIDES: dict[str, int] = {"calf_raise_pulse": 3}
HYSTERESIS_OVERRIDES: dict[str, float] = {"calf_raise_pulse": 5.0}
GRID_SPAN_DEG = 15.0
GRID_STEP_DEG = 5.0
FINE_GRID_SPAN_DEG = 25.0
FINE_GRID_STEP_DEG = 1.0
ARM_CIRCLE_FULL_GRID = True
MIN_GAP_DEG = 5.0
DEFAULT_MIN_REP_DUR_SEC = 0.5
DEFAULT_MIN_REP_ROM_DEG = 10.0
LOCAL_MIN_WINDOW = 2

# Gerakan cepat / ROM kecil butuh ambang kualitas lebih longgar.
FAST_MOVEMENTS = {
    "arm_circle", "shoulder_taps", "calf_raise_single_leg",
    "calf_raise_pulse", "jump_squat",
}
SMALL_ROM_MOVEMENTS = {
    "shoulder_taps", "superman", "calf_raise_single_leg",
    "calf_raise_pulse",
}

# Status yang ditetapkan manual (tidak boleh diklaim exact-match).
FORCED_STATUS: dict[str, str] = {
    "shoulder_taps": "needs_trajectory_metric",
    "bird_dog": "needs_revalidation",
    "arm_circle": "provisional",
    "reverse_plank": "static_duration",
}
TARGET_HOLD_SEC: dict[str, float] = {"reverse_plank": 30.0}

# Video dengan tracking drift (pose inverted/overhead) pakai IMAGE mode.
# Wall-walk WAJIB static mode: VIDEO mode tracking drift di 3-10 dtk
# (sudut jatuh ke 0-17 derajat padahal pose diam ~157 derajat).
STATIC_MODE_FILES: set[str] = {"Wall-walk-SnapYT.App.mp4", "Wall-Walk2.mp4"}

# Override threshold per movement (dari hasil sweep manual + uji stabilitas).
# wall_walk_hold: video mulai di sudut rendah (~27 derajat), naik ke ~154,
# turun, lalu naik lagi. Threshold default (up=135) melewatkan siklus
# pertama. up=120 memberi 1 rep pada smooth 3/5 tetapi gagal di smooth 7;
# up=115 stabil di 3/5/7. Override ini dipertahankan bersama STATIC mode.
#
# calf_raise_single_leg: video "dynamic single-leg calf raise standing"
# (11 angkat cepat penuh). Grid search mentah memilih 111/116 h10 (margin
# 0.65°, rapuh). Sweep manual: 120/100 h5 memberi 11/11 rep valid, stabil
# HANYA di smooth 3 (s5=2, s7=0), margin ~1.0° — pola arm_circle.
THRESHOLD_OVERRIDES: dict[str, dict[str, float]] = {
    "wall_walk_hold": {"up": 115.0, "down": 25.0},
    "calf_raise_single_leg": {"up": 120.0, "down": 100.0},
    # calf_raise_pulse: sinyal pulse sempit di zona atas (~130-160°).
    # Grid mentah memilih 150/126 (0 rep); sweep manual h5/s3 di band
    # 145/138 memberi 15 rep valid di sisi kiri (target visual 30,
    # detektor 2D + sampling 15 fps undercount - status jujur fallback).
    "calf_raise_pulse": {"up": 145.0, "down": 138.0},
}

ACTIVE_STATUSES = {"calibrate", "calibrate_static", "perlu_tuning"}
SKIP_STATUSES = {"butuh_rekaman_ulang", "duplicate"}


@dataclass(frozen=True)
class ManifestRow:
    file: str
    movement_id: str
    group: str
    joint_name: str
    parent: int
    joint: int
    child: int
    right_parent: int
    right_joint: int
    right_child: int
    camera_angle_target: str
    camera_angle_current: str
    exercise_type: str
    status: str
    expected_reps: str
    notes: str


@dataclass(frozen=True)
class LabelRow:
    file: str
    movement_id: str
    candidate_reps_left: str
    candidate_reps_right: str
    expected_reps_left: str
    expected_reps_right: str
    target_duration_sec: str
    confirmed: str
    status: str
    notes: str


@dataclass
class VideoSeries:
    file: str
    fps: float
    frame_count: int
    width: int
    height: int
    sample_fps: float
    timestamps: list[float]
    left: list[Optional[float]]
    right: list[Optional[float]]
    detection: int
    total: int
    review_frames: list[tuple[np.ndarray, object, float]]


def _ensure_dirs() -> None:
    for path in (OUT_DIR, SERIES_DIR, CURVES_DIR, REVIEW_DIR, FRAMES_DIR, REPORT_DIR):
        path.mkdir(parents=True, exist_ok=True)


def read_manifest(path: Path) -> list[ManifestRow]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = []
        for raw in reader:
            rows.append(
                ManifestRow(
                    file=(raw.get("file") or "").strip(),
                    movement_id=(raw.get("movement_id") or "").strip(),
                    group=(raw.get("group") or "").strip(),
                    joint_name=(raw.get("joint_name") or "").strip(),
                    parent=int(raw["parent"]),
                    joint=int(raw["joint"]),
                    child=int(raw["child"]),
                    right_parent=int(raw["right_parent"]),
                    right_joint=int(raw["right_joint"]),
                    right_child=int(raw["right_child"]),
                    camera_angle_target=(raw.get("camera_angle_target") or "").strip(),
                    camera_angle_current=(raw.get("camera_angle_current") or "").strip(),
                    exercise_type=(raw.get("exercise_type") or "dynamic").strip(),
                    status=(raw.get("status") or "").strip(),
                    expected_reps=(raw.get("expected_reps") or "").strip(),
                    notes=(raw.get("notes") or "").strip(),
                )
            )
    return rows


def read_labels(path: Path) -> dict[str, LabelRow]:
    labels: dict[str, LabelRow] = {}
    if not path.exists():
        return labels
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for raw in csv.DictReader(f):
            file = (raw.get("file") or "").strip()
            if not file:
                continue
            labels[file] = LabelRow(
                file=file,
                movement_id=(raw.get("movement_id") or "").strip(),
                candidate_reps_left=(raw.get("candidate_reps_left") or "").strip(),
                candidate_reps_right=(raw.get("candidate_reps_right") or "").strip(),
                expected_reps_left=(raw.get("expected_reps_left") or "").strip(),
                expected_reps_right=(raw.get("expected_reps_right") or "").strip(),
                target_duration_sec=(raw.get("target_duration_sec") or "").strip(),
                confirmed=(raw.get("confirmed") or "no").strip(),
                status=(raw.get("status") or "").strip(),
                notes=(raw.get("notes") or "").strip(),
            )
    return labels


def _clean_note(notes: str) -> str:
    text = (notes or "").strip()
    if text.startswith("status="):
        return ""
    if "; status=" in text:
        text = text.split("; status=")[0]
    return text.strip("; ")


def _merge_notes(manifest_note: str, label_note: str) -> str:
    a = _clean_note(manifest_note)
    b = _clean_note(label_note)
    if not a:
        return b
    if not b or b == a or a in b or b in a:
        return a
    return f"{a}; {b}"


def _parse_int(value: str) -> Optional[int]:
    value = (value or "").strip()
    if not value:
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _angle_from_landmarks(lm, triplets, width: int, height: int) -> Optional[float]:
    a, b, c = triplets
    if min(lm[a].visibility, lm[b].visibility, lm[c].visibility) < MIN_VISIBILITY:
        return None
    return calculate_angle(
        (lm[a].x * width, lm[a].y * height),
        (lm[b].x * width, lm[b].y * height),
        (lm[c].x * width, lm[c].y * height),
    )


def extract_video(
    estimator: PoseEstimator,
    row: ManifestRow,
    timestamp_offset: int,
) -> tuple[VideoSeries, int]:
    path = ROOT / "data" / row.file
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"Tidak bisa membuka video: {path}")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    if fps <= 0:
        cap.release()
        raise RuntimeError(f"FPS tidak valid: {path}")

    stride = max(1, int(round(fps / TARGET_SAMPLE_FPS)))
    sample_fps = fps / stride
    targets = [max(0, min(frame_count - 1, int(frame_count * f))) for f in REVIEW_FRACTIONS]
    captured = [False] * len(targets)

    left: list[Optional[float]] = []
    right: list[Optional[float]] = []
    timestamps: list[float] = []
    review_frames: list[tuple[np.ndarray, object, float]] = []
    detection = 0
    total = 0
    max_ts = timestamp_offset
    idx = 0

    while True:
        ok = cap.grab()
        if not ok:
            break
        if idx % stride != 0:
            idx += 1
            continue

        ok, frame = cap.retrieve()
        if not ok or frame is None:
            break

        ts_ms = timestamp_offset + int(round(idx * 1000.0 / fps))
        if ts_ms <= max_ts:
            ts_ms = max_ts + 1
        max_ts = ts_ms

        if row.file in STATIC_MODE_FILES:
            result = estimator.detect_static(frame)
        else:
            result = estimator.detect(frame, ts_ms)
        total += 1
        left_a = right_a = None

        if result.detected and len(result.landmarks) >= 33:
            detection += 1
            lm = result.landmarks
            left_a = _angle_from_landmarks(
                lm, (row.parent, row.joint, row.child), width, height
            )
            right_a = _angle_from_landmarks(
                lm,
                (row.right_parent, row.right_joint, row.right_child),
                width,
                height,
            )

            for i, target in enumerate(targets):
                if not captured[i] and idx >= target:
                    review_frames.append((frame.copy(), lm, idx / fps))
                    captured[i] = True

        left.append(left_a)
        right.append(right_a)
        timestamps.append(idx / fps)
        idx += 1

    cap.release()

    series = VideoSeries(
        file=row.file,
        fps=fps,
        frame_count=frame_count,
        width=width,
        height=height,
        sample_fps=sample_fps,
        timestamps=timestamps,
        left=left,
        right=right,
        detection=detection,
        total=total,
        review_frames=review_frames,
    )
    return series, max_ts + 1000


def _valid_array(values: Sequence[Optional[float]]) -> np.ndarray:
    arr = np.array([np.nan if v is None else float(v) for v in values], dtype=float)
    return arr


def _side_stats(values: Sequence[Optional[float]]) -> tuple[int, float]:
    arr = _valid_array(values)
    valid = arr[~np.isnan(arr)]
    if len(valid) < 2:
        return 0, 0.0
    separation = float(np.percentile(valid, 90) - np.percentile(valid, 10))
    return int(len(valid)), separation


def choose_side(left: Sequence[Optional[float]], right: Sequence[Optional[float]]) -> str:
    left_n, left_sep = _side_stats(left)
    right_n, right_sep = _side_stats(right)
    if left_n == 0 and right_n == 0:
        return "L"
    if left_n >= right_n:
        side = "L"
    else:
        side = "R"
    # Jika jumlah frame valid mirip, pilih sisi dengan rentang sudut lebih lebar.
    if min(left_n, right_n) >= 0.8 * max(left_n, right_n):
        side = "L" if left_sep >= right_sep else "R"
    return side


def propose_thresholds(values: Sequence[Optional[float]]) -> Optional[dict]:
    arr = _valid_array(values)
    valid = arr[~np.isnan(arr)]
    if len(valid) < 5:
        return None

    p10, p50, p90 = np.percentile(valid, [10, 50, 90])
    separation = float(p90 - p10)
    if separation < 5.0:
        return None

    down = float(p10 + THRESHOLD_MARGIN * separation)
    up = float(p90 - THRESHOLD_MARGIN * separation)
    if up <= down:
        mid = float((p10 + p90) / 2.0)
        down = mid - 2.5
        up = mid + 2.5

    return {
        "p10": float(p10),
        "median": float(p50),
        "p90": float(p90),
        "min": float(np.nanmin(valid)),
        "max": float(np.nanmax(valid)),
        "separation": separation,
        "down": down,
        "up": up,
    }


def analyze_dynamic(
    values: Sequence[Optional[float]],
    sample_fps: float,
    up: float,
    down: float,
) -> dict:
    result = count_reps(
        values,
        up_threshold=up,
        down_threshold=down,
        hysteresis=HYSTERESIS,
        smooth_window=SMOOTH_WINDOW,
    )
    roms = [float(rep.rom) for rep in result.reps]
    durations = [
        float(rep.duration_frames) / sample_fps for rep in result.reps
    ]
    consistency = None
    if result.count >= 3:
        consistency = compute_consistency(extract_rep_curves(values, result))
    return {
        "reps": result.count,
        "rom_p75": float(np.percentile(roms, 75)) if roms else None,
        "mean_rep_sec": float(np.mean(durations)) if durations else None,
        "consistency": consistency,
        "rep_result": result,
    }


def analyze_both_sides(row: ManifestRow, series: VideoSeries) -> dict[str, dict]:
    sides: dict[str, dict] = {}
    override = THRESHOLD_OVERRIDES.get(row.movement_id)
    for side, values in (("L", series.left), ("R", series.right)):
        valid_n, separation = _side_stats(values)
        thresholds = propose_thresholds(values)
        if thresholds is not None and override is not None:
            # Override up/down (mis. karena video dimulai di bawah
            # threshold), tapi tetap pakai p10/p90 utk info distribusi.
            thresholds = {**thresholds, "down": override["down"], "up": override["up"]}
        analysis = None
        if thresholds is not None:
            analysis = analyze_dynamic(
                values,
                series.sample_fps,
                thresholds["up"],
                thresholds["down"],
            )
        sides[side] = {
            "valid_n": valid_n,
            "separation": separation,
            "thresholds": thresholds,
            "analysis": analysis,
        }
    return sides


def _movement_min_dur(movement_id: str) -> float:
    if movement_id in FAST_MOVEMENTS:
        return 0.3
    return DEFAULT_MIN_REP_DUR_SEC


def _movement_min_rom(movement_id: str) -> float:
    if movement_id in SMALL_ROM_MOVEMENTS:
        return 8.0
    return DEFAULT_MIN_REP_ROM_DEG


def _grid_values(
    center: float,
    low: float = 0.0,
    high: float = 180.0,
    span: float = GRID_SPAN_DEG,
    step: float = GRID_STEP_DEG,
) -> list[float]:
    start = math.floor((center - span) / step) * step
    end = math.ceil((center + span) / step) * step
    values = []
    v = start
    while v <= end + 1e-9:
        if low <= v <= high:
            values.append(float(v))
        v += step
    return values


def _full_grid(
    low: float = 0.0, high: float = 180.0, step: float = GRID_STEP_DEG
) -> list[float]:
    values = []
    v = low
    while v <= high + 1e-9:
        values.append(float(v))
        v += step
    return values


def _quality_issues(
    rep,
    smoothed: np.ndarray,
    sample_fps: float,
    min_dur: float,
    min_rom: float,
) -> list[str]:
    issues: list[str] = []
    duration = rep.duration_frames / sample_fps
    if duration < min_dur:
        issues.append(f"durasi {duration:.2f}s < {min_dur:.2f}s")
    if rep.rom < min_rom:
        issues.append(f"ROM {rep.rom:.1f} < {min_rom:.1f}")
    if not (0 <= rep.start_idx < rep.valley_idx < rep.end_idx < len(smoothed)):
        issues.append("indeks repetisi tidak berurutan")
        return issues
    valley = smoothed[rep.valley_idx]
    lo = max(0, rep.valley_idx - LOCAL_MIN_WINDOW)
    hi = min(len(smoothed), rep.valley_idx + LOCAL_MIN_WINDOW + 1)
    neighbours = smoothed[lo:hi]
    neighbours = neighbours[~np.isnan(neighbours)]
    if len(neighbours) and valley > float(np.min(neighbours)) + 1e-6:
        issues.append("valley bukan local minimum")
    return issues


def evaluate_combo(
    values: Sequence[Optional[float]],
    up: float,
    down: float,
    hysteresis: float,
    smooth_window: int,
    sample_fps: float,
    min_dur: float,
    min_rom: float,
) -> dict:
    smoothed = smooth_angles(values, window=smooth_window)
    result = count_reps(
        values,
        up_threshold=up,
        down_threshold=down,
        hysteresis=hysteresis,
        smooth_window=smooth_window,
    )
    kept = []
    issues: list[str] = []
    for rep in result.reps:
        rep_issues = _quality_issues(
            rep, smoothed, sample_fps, min_dur, min_rom
        )
        if rep_issues:
            issues.append(
                f"rep valley@{rep.valley_idx}: " + "; ".join(rep_issues)
            )
        else:
            kept.append(rep)

    duplicate_guard = max(1, int(round(min_dur * sample_fps / 2.0)))
    for prev, cur in zip(kept, kept[1:]):
        if cur.valley_idx - prev.valley_idx < duplicate_guard:
            issues.append(
                f"valley berdekatan {prev.valley_idx}->{cur.valley_idx}"
            )

    margins = []
    durations = []
    roms = []
    for rep in kept:
        margins.append(rep.peak_angle - up)
        margins.append(down - rep.valley_angle)
        durations.append(rep.duration_frames / sample_fps)
        roms.append(rep.rom)

    return {
        "raw": result.count,
        "kept": kept,
        "issues": issues,
        "clean": not issues and result.count == len(kept),
        "margin": min(margins) if margins else None,
        "min_dur": min(durations) if durations else None,
        "min_rom": min(roms) if roms else None,
    }


def _analysis_from_kept(
    values: Sequence[Optional[float]],
    kept: list,
    sample_fps: float,
) -> dict:
    roms = [float(rep.rom) for rep in kept]
    durations = [float(rep.duration_frames) / sample_fps for rep in kept]
    consistency = None
    if len(kept) >= 3:
        arr = _valid_array(values)
        curves = [arr[rep.start_idx : rep.end_idx + 1] for rep in kept]
        consistency = compute_consistency(curves)
    return {
        "reps": len(kept),
        "rom_p75": float(np.percentile(roms, 75)) if roms else None,
        "mean_rep_sec": float(np.mean(durations)) if durations else None,
        "consistency": consistency,
        "kept": kept,
    }


def _classify_status(
    movement_id: str,
    all_match: bool,
    stable: bool,
    diffs: int,
) -> str:
    forced = FORCED_STATUS.get(movement_id)
    if forced:
        return forced
    if all_match and stable:
        return "exact_match"
    if all_match:
        return "unstable"
    if diffs <= 1 and stable:
        return "fallback"
    if diffs <= 1:
        return "unstable"
    return "fallback"


def grid_search_movement(
    row: ManifestRow,
    series: VideoSeries,
    targets: dict[str, Optional[int]],
) -> Optional[dict]:
    validated = [
        (side, target)
        for side, target in (("L", targets.get("L")), ("R", targets.get("R")))
        if target is not None
    ]
    if not validated:
        return None

    min_dur = _movement_min_dur(row.movement_id)
    min_rom = _movement_min_rom(row.movement_id)
    override = THRESHOLD_OVERRIDES.get(row.movement_id)

    if override is not None:
        downs = [float(override["down"])]
        ups = [float(override["up"])]
    elif row.movement_id == "arm_circle" and ARM_CIRCLE_FULL_GRID:
        # Sinyal pendek dan threshold optimal jauh di bawah p90; cari penuh.
        downs = _full_grid(step=GRID_STEP_DEG)
        ups = _full_grid(step=GRID_STEP_DEG)
    else:
        if row.movement_id in FAST_MOVEMENTS or row.movement_id in SMALL_ROM_MOVEMENTS:
            span = FINE_GRID_SPAN_DEG
            step = FINE_GRID_STEP_DEG
        else:
            span = GRID_SPAN_DEG
            step = GRID_STEP_DEG
        down_set: set[float] = set()
        up_set: set[float] = set()
        for side, _target in validated:
            values = series.left if side == "L" else series.right
            arr = _valid_array(values)
            valid = arr[~np.isnan(arr)]
            if len(valid) < 5:
                continue
            p10, p90 = np.percentile(valid, [10, 90])
            down_set.update(_grid_values(float(p10), span=span, step=step))
            up_set.update(_grid_values(float(p90), span=span, step=step))
        downs = sorted(down_set)
        ups = sorted(up_set)

    if not downs or not ups:
        return None

    smooth_window = SMOOTH_WINDOW_OVERRIDES.get(
        row.movement_id, SMOOTH_WINDOW
    )
    hysteresis_values = (
        [HYSTERESIS_OVERRIDES[row.movement_id]]
        if row.movement_id in HYSTERESIS_OVERRIDES
        else list(GRID_HYSTERESIS)
    )

    candidates: list[dict] = []
    for down in downs:
        for up in ups:
            if up - down < MIN_GAP_DEG:
                continue
            for hysteresis in hysteresis_values:
                per_side: dict[str, dict] = {}
                matches = 0
                diffs = 0
                clean = True
                for side, target in validated:
                    values = series.left if side == "L" else series.right
                    ev = evaluate_combo(
                        values,
                        up,
                        down,
                        hysteresis,
                        smooth_window,
                        series.sample_fps,
                        min_dur,
                        min_rom,
                    )
                    per_side[side] = ev
                    if not ev["clean"]:
                        clean = False
                    if ev["clean"] and len(ev["kept"]) == target:
                        matches += 1
                    diffs += abs(len(ev["kept"]) - target)
                all_match = clean and matches == len(validated)
                candidates.append(
                    {
                        "up": up,
                        "down": down,
                        "hysteresis": hysteresis,
                        "per_side": per_side,
                        "matches": matches,
                        "diffs": diffs,
                        "all_match": all_match,
                        "clean": clean,
                        "margin": min(
                            (
                                ev["margin"]
                                for ev in per_side.values()
                                if ev["margin"] is not None
                            ),
                            default=None,
                        ),
                    }
                )

    if not candidates:
        return None

    def rank(item: dict) -> tuple:
        return (
            1 if item["all_match"] else 0,
            -item["diffs"],
            item["margin"] if item["margin"] is not None else -999.0,
        )

    candidates.sort(key=rank, reverse=True)
    top = candidates[:50]

    for item in top:
        stable = True
        smooth_counts: dict[int, dict[str, int]] = {}
        for sw in GRID_SMOOTH_WINDOWS:
            counts: dict[str, int] = {}
            ok = True
            for side, target in validated:
                values = series.left if side == "L" else series.right
                ev = evaluate_combo(
                    values,
                    item["up"],
                    item["down"],
                    item["hysteresis"],
                    sw,
                    series.sample_fps,
                    min_dur,
                    min_rom,
                )
                counts[side] = len(ev["kept"])
                if not ev["clean"] or len(ev["kept"]) != target:
                    ok = False
            smooth_counts[sw] = counts
            if not ok:
                stable = False
        item["stable"] = stable
        item["smooth_counts"] = smooth_counts

    def final_rank(item: dict) -> tuple:
        return (
            1 if item["all_match"] else 0,
            1 if item["stable"] else 0,
            item["margin"] if item["margin"] is not None else -999.0,
            -item["diffs"],
        )

    best = max(top, key=final_rank)
    chosen = best["per_side"]

    analyses: dict[str, Optional[dict]] = {}
    rep_times: dict[str, list[float]] = {}
    match: dict[str, Optional[bool]] = {}
    for side, values in (("L", series.left), ("R", series.right)):
        ev = chosen.get(side)
        if ev is None:
            analyses[side] = None
            match[side] = None
            rep_times[side] = []
            continue
        analyses[side] = _analysis_from_kept(values, ev["kept"], series.sample_fps)
        match[side] = (
            ev["clean"] and len(ev["kept"]) == targets[side]
            if targets.get(side) is not None
            else None
        )
        rep_times[side] = [
            float(series.timestamps[rep.valley_idx]) for rep in ev["kept"]
        ]

    all_match = best["all_match"]
    stable = bool(best["stable"])
    validation_status = _classify_status(
        row.movement_id, all_match, stable, best["diffs"]
    )
    if validation_status == "needs_trajectory_metric":
        # Jangan tampilkan "match" untuk metrik yang belum valid.
        match = {side: None for side in match}

    fp_bits = []
    for side, _target in validated:
        ev = chosen[side]
        fp_bits.append(
            f"{side}: raw={ev['raw']} valid={len(ev['kept'])}"
            + ("" if ev["clean"] else f" issues={len(ev['issues'])}")
        )
    false_positive_check = (
        ("pass" if all(ev["clean"] for ev in chosen.values()) else "review")
        + " (" + ", ".join(fp_bits) + ")"
    )

    return {
        "up": best["up"],
        "down": best["down"],
        "hysteresis": best["hysteresis"],
        "smooth_window": smooth_window,
        "analyses": analyses,
        "match": match,
        "targets": targets,
        "all_match": all_match,
        "stable": stable,
        "margin": best["margin"],
        "min_gap": best["up"] - best["down"],
        "diffs": best["diffs"],
        "smooth_counts": best.get("smooth_counts", {}),
        "validation_status": validation_status,
        "false_positive_check": false_positive_check,
        "rep_times": rep_times,
        "min_dur": min(
            (
                ev["min_dur"]
                for ev in chosen.values()
                if ev["min_dur"] is not None
            ),
            default=None,
        ),
        "min_rom": min(
            (
                ev["min_rom"]
                for ev in chosen.values()
                if ev["min_rom"] is not None
            ),
            default=None,
        ),
    }


def choose_dynamic_side(row: ManifestRow, sides: dict[str, dict]) -> str:
    max_valid = max(item["valid_n"] for item in sides.values())
    if max_valid == 0:
        return "L"

    eligible = [
        side
        for side, item in sides.items()
        if item["analysis"] is not None
        and item["valid_n"] >= 0.8 * max_valid
    ]
    if not eligible:
        return max(sides, key=lambda side: sides[side]["valid_n"])

    front_view = (
        row.camera_angle_current in {"front", "oblique"}
        or row.camera_angle_target in {"front", "oblique"}
    )
    if front_view:
        # Front/overhead: pilih sisi dengan sinyal paling informatif.
        def score(side: str) -> tuple:
            analysis = sides[side]["analysis"]
            return (
                analysis["reps"],
                analysis["consistency"] if analysis["consistency"] is not None else -1.0,
                sides[side]["separation"],
                sides[side]["valid_n"],
            )
    else:
        # Side view: sisi dekat biasanya punya visibility lebih tinggi.
        def score(side: str) -> tuple:
            analysis = sides[side]["analysis"]
            return (
                sides[side]["valid_n"],
                sides[side]["separation"],
                analysis["reps"],
            )

    return max(eligible, key=score)


def analyze_static(
    values: Sequence[Optional[float]],
    sample_fps: float,
) -> dict:
    arr = _valid_array(values)
    valid = arr[~np.isnan(arr)]
    if len(valid) < 5:
        return {
            "median": None,
            "band_low": None,
            "band_high": None,
            "hold_sec": None,
            "hold_start": None,
            "hold_end": None,
        }

    median = float(np.median(valid))
    low = median - STATIC_BAND_DEG
    high = median + STATIC_BAND_DEG
    mask = (arr >= low) & (arr <= high)

    best_start = best_end = -1
    run_start = None
    for i, ok in enumerate(mask):
        if ok and run_start is None:
            run_start = i
        if (not ok or i == len(mask) - 1) and run_start is not None:
            run_end = i if not ok else i + 1
            if (run_end - run_start) > (best_end - best_start):
                best_start, best_end = run_start, run_end
            run_start = None

    hold_sec = (
        (best_end - best_start) / sample_fps if best_start >= 0 else None
    )
    return {
        "median": median,
        "band_low": low,
        "band_high": high,
        "hold_sec": hold_sec,
        "hold_start": best_start if best_start >= 0 else None,
        "hold_end": best_end if best_start >= 0 else None,
    }


def save_series_csv(series: VideoSeries) -> Path:
    path = SERIES_DIR / f"{Path(series.file).stem}.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["sample_idx", "timestamp_sec", "left_angle", "right_angle"])
        for i, (ts, left_a, right_a) in enumerate(
            zip(series.timestamps, series.left, series.right)
        ):
            writer.writerow(
                [
                    i,
                    f"{ts:.4f}",
                    "" if left_a is None else f"{left_a:.2f}",
                    "" if right_a is None else f"{right_a:.2f}",
                ]
            )
    return path


def save_review_frames(row: ManifestRow, series: VideoSeries) -> None:
    stem = Path(row.file).stem
    for i, (frame, landmarks, ts) in enumerate(series.review_frames, start=1):
        out = frame.copy()
        if landmarks is not None:
            draw_pose_on_frame(out, landmarks, inplace=True)
        label = f"{row.movement_id} | {row.status} | {ts:.1f}s"
        cv2.rectangle(out, (0, 0), (out.shape[1], 28), (0, 0, 0), -1)
        cv2.putText(
            out,
            label,
            (8, 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )
        cv2.imwrite(
            str(FRAMES_DIR / f"{stem}_{i:02d}.jpg"),
            out,
            [cv2.IMWRITE_JPEG_QUALITY, 88],
        )


def _fit_tile(frame: np.ndarray, width: int = 320, height: int = 240) -> np.ndarray:
    h, w = frame.shape[:2]
    scale = min(width / w, height / h)
    new_w, new_h = max(1, int(w * scale)), max(1, int(h * scale))
    resized = cv2.resize(frame, (new_w, new_h))
    tile = np.zeros((height, width, 3), dtype=np.uint8)
    x0 = (width - new_w) // 2
    y0 = (height - new_h) // 2
    tile[y0 : y0 + new_h, x0 : x0 + new_w] = resized
    return tile


def build_contact_sheets(rows: list[ManifestRow]) -> list[Path]:
    outputs: list[Path] = []
    groups: dict[str, list[ManifestRow]] = {}
    for row in rows:
        groups.setdefault(row.group, []).append(row)

    for group, group_rows in groups.items():
        tile_rows = []
        for row in group_rows:
            stem = Path(row.file).stem
            tiles = []
            for i in range(1, 5):
                path = FRAMES_DIR / f"{stem}_{i:02d}.jpg"
                frame = cv2.imread(str(path))
                if frame is None:
                    frame = np.zeros((240, 320, 3), dtype=np.uint8)
                tile = _fit_tile(frame)
                cv2.putText(
                    tile,
                    row.movement_id[:32],
                    (6, 18),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.45,
                    (0, 255, 255),
                    1,
                    cv2.LINE_AA,
                )
                tiles.append(tile)
            if tiles:
                tile_rows.append(np.hstack(tiles))
        if not tile_rows:
            continue

        sheet = np.vstack(tile_rows)
        title = f"{group.upper()} - review (Provisional)"
        cv2.rectangle(sheet, (0, 0), (sheet.shape[1], 34), (0, 0, 0), -1)
        cv2.putText(
            sheet,
            title,
            (8, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        out = REVIEW_DIR / f"contact_sheet_{group}.jpg"
        cv2.imwrite(str(out), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
        outputs.append(out)
    return outputs


def plot_dynamic(
    row: ManifestRow,
    series: VideoSeries,
    side: str,
    thresholds: dict,
    analysis: dict,
    out_path: Path,
    validation_status: str = "",
    expected: Optional[int] = None,
) -> None:
    t = np.array(series.timestamps, dtype=float)
    left = _valid_array(series.left)
    right = _valid_array(series.right)
    used = left if side == "L" else right

    fig = Figure(figsize=(12, 4.5), dpi=120)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.plot(t, left, color="#1f77b4", alpha=0.35, linewidth=1.0, label="Kiri")
    ax.plot(t, right, color="#ff7f0e", alpha=0.35, linewidth=1.0, label="Kanan")
    ax.plot(t, used, color="#111111", linewidth=1.4, label=f"Dipakai: {side}")
    ax.axhline(thresholds["up"], color="#2ca02c", linestyle="--", linewidth=1.0,
               label=f"up={thresholds['up']:.1f}")
    ax.axhline(thresholds["down"], color="#d62728", linestyle="--", linewidth=1.0,
               label=f"down={thresholds['down']:.1f}")

    reps = analysis.get("kept")
    if reps is None:
        reps = analysis["rep_result"].reps
    for i, rep in enumerate(reps, start=1):
        ax.scatter(
            [t[rep.valley_idx]],
            [used[rep.valley_idx]],
            color="#d62728",
            s=28,
            zorder=5,
        )
        ax.annotate(
            str(i),
            (t[rep.valley_idx], used[rep.valley_idx]),
            textcoords="offset points",
            xytext=(0, -14),
            ha="center",
            fontsize=8,
            color="#d62728",
        )

    status_note = validation_status.upper() if validation_status else row.status.upper()
    if row.status == "butuh_rekaman_ulang":
        status_note += " - TIDAK DIKALIBRASI"
    target_note = f"target={expected} | " if expected is not None else ""
    stats = (
        f"{target_note}kandidat rep={analysis['reps']} | "
        f"ROM p75={_fmt(analysis['rom_p75'])} | "
        f"durasi={_fmt(analysis['mean_rep_sec'])} s | "
        f"cons={_fmt(analysis['consistency'])} | {status_note}"
    )
    ax.text(
        0.01,
        0.98,
        stats,
        transform=ax.transAxes,
        va="top",
        ha="left",
        fontsize=8,
        bbox=dict(facecolor="white", alpha=0.8, edgecolor="#cccccc"),
    )
    ax.set_title(
        f"{row.movement_id} | {row.file} | sisi={side} | {row.camera_angle_current}",
        fontsize=10,
    )
    ax.set_xlabel("Waktu (detik)")
    ax.set_ylabel(f"Sudut {row.joint_name} (derajat)")
    ax.grid(True, alpha=0.2)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.18),
        fontsize=7,
        ncol=3,
        frameon=False,
    )
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")


def plot_static(
    row: ManifestRow,
    series: VideoSeries,
    side: str,
    analysis: dict,
    out_path: Path,
) -> None:
    t = np.array(series.timestamps, dtype=float)
    left = _valid_array(series.left)
    right = _valid_array(series.right)
    used = left if side == "L" else right

    fig = Figure(figsize=(12, 4.5), dpi=120)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.plot(t, left, color="#1f77b4", alpha=0.35, linewidth=1.0, label="Kiri")
    ax.plot(t, right, color="#ff7f0e", alpha=0.35, linewidth=1.0, label="Kanan")
    ax.plot(t, used, color="#111111", linewidth=1.4, label=f"Dipakai: {side}")
    if analysis["band_low"] is not None:
        ax.axhline(analysis["band_low"], color="#2ca02c", linestyle="--", linewidth=1.0)
        ax.axhline(analysis["band_high"], color="#2ca02c", linestyle="--", linewidth=1.0)
        ax.fill_between(
            t,
            analysis["band_low"],
            analysis["band_high"],
            color="#2ca02c",
            alpha=0.08,
        )
    if (
        analysis["hold_start"] is not None
        and analysis["hold_end"] is not None
    ):
        ax.axvspan(
            t[analysis["hold_start"]],
            t[min(analysis["hold_end"], len(t) - 1)],
            color="#ffbf00",
            alpha=0.20,
            label="hold terpanjang",
        )

    stats = (
        f"median={_fmt(analysis['median'])} | "
        f"band={_fmt(analysis['band_low'])}..{_fmt(analysis['band_high'])} | "
        f"hold={_fmt(analysis['hold_sec'])} s | {row.status.upper()}"
    )
    ax.text(
        0.01,
        0.98,
        stats,
        transform=ax.transAxes,
        va="top",
        ha="left",
        fontsize=8,
        bbox=dict(facecolor="white", alpha=0.8, edgecolor="#cccccc"),
    )
    ax.set_title(
        f"{row.movement_id} | {row.file} | sisi={side} | {row.camera_angle_current}",
        fontsize=10,
    )
    ax.set_xlabel("Waktu (detik)")
    ax.set_ylabel(f"Sudut {row.joint_name} (derajat)")
    ax.grid(True, alpha=0.2)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.18),
        fontsize=7,
        ncol=3,
        frameon=False,
    )
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")


def _fmt(value) -> str:
    if value is None:
        return "-"
    try:
        f = float(value)
    except (TypeError, ValueError):
        return "-"
    if math.isnan(f):
        return "-"
    return f"{f:.1f}"


def confidence_for(row: ManifestRow, metrics: dict) -> str:
    if row.status == "butuh_rekaman_ulang":
        return "re-record"
    if row.status == "duplicate":
        return "duplicate"
    validation_status = metrics.get("validation_status", "")
    if validation_status == "static_duration":
        return "provisional-static"
    if validation_status in {
        "fallback",
        "unstable",
        "provisional",
        "needs_revalidation",
        "needs_trajectory_metric",
    }:
        return "C-provisional"
    if row.status == "calibrate_static":
        return "provisional-static"
    if row.status == "perlu_tuning":
        return "C-provisional"
    if (
        metrics.get("valid_ratio", 0.0) >= 0.90
        and metrics.get("separation", 0.0) >= 25.0
    ):
        return "B-provisional"
    return "C-provisional"


def write_report(metrics_rows: list[dict]) -> None:
    fields = [
        "file",
        "movement_id",
        "group",
        "status",
        "validation_status",
        "exercise_type",
        "camera_angle_current",
        "camera_angle_target",
        "side",
        "valid_ratio",
        "detection_ratio",
        "separation",
        "down",
        "up",
        "hysteresis",
        "smooth_window",
        "expected_reps_left",
        "expected_reps_right",
        "target_hold_sec",
        "reps_left",
        "reps_right",
        "reps_used",
        "rom_p75",
        "mean_rep_sec",
        "consistency",
        "hold_sec",
        "match_left",
        "match_right",
        "stable_all_smooth",
        "margin_deg",
        "min_gap_deg",
        "min_rep_dur_sec",
        "min_rep_rom_deg",
        "false_positive_check",
        "validated_rep_times_sec",
        "confidence",
        "notes",
    ]
    with REPORT_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in metrics_rows:
            writer.writerow({key: row.get(key, "") for key in fields})


LABEL_FIELDS = [
    "file",
    "movement_id",
    "candidate_reps_left",
    "candidate_reps_right",
    "expected_reps_left",
    "expected_reps_right",
    "target_duration_sec",
    "confirmed",
    "status",
    "notes",
]


def _label_notes(row: dict) -> str:
    return _clean_note(str(row.get("notes", "")))


def write_labels(metrics_rows: list[dict]) -> None:
    existing = read_labels(LABELS_PATH)
    rows = []
    seen: set[str] = set()

    for row in metrics_rows:
        file = row.get("file", "")
        if not file:
            continue
        old = existing.get(file)
        if row.get("status") in {"missing", "error"}:
            if old is not None:
                rows.append(
                    {
                        "file": old.file,
                        "movement_id": old.movement_id,
                        "candidate_reps_left": old.candidate_reps_left,
                        "candidate_reps_right": old.candidate_reps_right,
                        "expected_reps_left": old.expected_reps_left,
                        "expected_reps_right": old.expected_reps_right,
                        "target_duration_sec": old.target_duration_sec,
                        "confirmed": old.confirmed,
                        "status": old.status,
                        "notes": old.notes,
                    }
                )
                seen.add(file)
            continue
        if row.get("status") not in ACTIVE_STATUSES and row.get("status") != "calibrate_static":
            continue

        validation_status = row.get("validation_status", "")
        if not validation_status and old is not None:
            validation_status = old.status
        old_notes = _clean_note(old.notes) if old is not None else ""
        rows.append(
            {
                "file": file,
                "movement_id": row.get("movement_id", ""),
                "candidate_reps_left": row.get("reps_left", ""),
                "candidate_reps_right": row.get("reps_right", ""),
                "expected_reps_left": (
                    old.expected_reps_left
                    if old is not None
                    else row.get("expected_reps_left", "")
                ),
                "expected_reps_right": (
                    old.expected_reps_right
                    if old is not None
                    else row.get("expected_reps_right", "")
                ),
                "target_duration_sec": (
                    old.target_duration_sec
                    if old is not None
                    else row.get("target_hold_sec", "")
                ),
                "confirmed": old.confirmed if old is not None else "no",
                "status": validation_status,
                "notes": (
                    old_notes
                    or row.get("base_notes", "")
                    or _label_notes(row)
                ),
            }
        )
        seen.add(file)

    for file, old in existing.items():
        if file in seen:
            continue
        rows.append(
            {
                "file": old.file,
                "movement_id": old.movement_id,
                "candidate_reps_left": old.candidate_reps_left,
                "candidate_reps_right": old.candidate_reps_right,
                "expected_reps_left": old.expected_reps_left,
                "expected_reps_right": old.expected_reps_right,
                "target_duration_sec": old.target_duration_sec,
                "confirmed": old.confirmed,
                "status": old.status,
                "notes": old.notes,
            }
        )

    with LABELS_PATH.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=LABEL_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def write_summary(metrics_rows: list[dict]) -> None:
    lines = [
        "# Calibration Report (Provisional)",
        "",
        "Dibuat otomatis oleh `calibrate_movements.py`.",
        "",
        "> **PROVISIONAL**: hanya 1 video per gerakan. Ini bukan validasi klinis.",
        "> Threshold perlu dikonfirmasi dari plot sebelum dipakai final.",
        "",
        "## Metode",
        f"- Sampling sekitar {TARGET_SAMPLE_FPS:.0f} fps.",
        f"- Grid up/down +/-{GRID_SPAN_DEG:.0f} derajat (step {GRID_STEP_DEG:.0f}), "
        f"hysteresis {sorted(GRID_HYSTERESIS)}, smoothing {list(GRID_SMOOTH_WINDOWS)}.",
        f"- Gap minimum up-down {MIN_GAP_DEG:.0f} derajat.",
        f"- Filter repetisi: durasi >= {DEFAULT_MIN_REP_DUR_SEC:.1f} dtk "
        f"(0.3 dtk untuk gerakan cepat), ROM >= {DEFAULT_MIN_REP_ROM_DEG:.0f} derajat "
        "(8 derajat untuk ROM kecil).",
        "- Setiap repetisi divalidasi posisinya: valley harus local minimum, "
        "durasi/ROM lolos filter, dan tidak ada valley berdekatan.",
        "- Kecocokan jumlah rep TIDAK otomatis berarti bebas false positive; "
        "lihat kolom `false_positive_check` dan `validated_rep_times_sec`.",
        "",
        "## Status validasi",
        "- `exact_match`: target per-sisi terpenuhi dan stabil di smoothing 3/5/7.",
        "- `unstable`: target terpenuhi pada satu smoothing tetapi tidak stabil.",
        "- `fallback`: target tidak terpenuhi persis; angka adalah fallback.",
        "- `needs_revalidation`: video belum cukup untuk menyelesaikan target.",
        "- `needs_trajectory_metric`: metrik sudut tidak mampu memisahkan target.",
        "- `provisional`: hasil sementara (video pendek/threshold rendah).",
        "- `static_duration`: target durasi, bukan jumlah rep.",
        "",
        "## Hasil",
        "| Movement | Validation | Target L/R | Actual L/R | Stable | Margin | "
        "Down/Up | Hyst | Reps used | ROM p75 | Confidence | Notes |",
        "|---|---|---|---|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for row in metrics_rows:
        notes = str(row.get("notes", "")).replace("|", "/")
        target = f"{row.get('expected_reps_left', '') or '-'}/" \
                 f"{row.get('expected_reps_right', '') or '-'}"
        actual = f"{row.get('reps_left', '') or '-'}/" \
                 f"{row.get('reps_right', '') or '-'}"
        lines.append(
            "| {movement_id} | {validation} | {target} | {actual} | {stable} | "
            "{margin} | {down}/{up} | {hyst} | {reps_used} | {rom_p75} | "
            "{confidence} | {notes} |".format(
                movement_id=row.get("movement_id", ""),
                validation=row.get("validation_status", ""),
                target=target,
                actual=actual,
                stable=row.get("stable_all_smooth", "") or "-",
                margin=_fmt(row.get("margin_deg")),
                down=_fmt(row.get("down")),
                up=_fmt(row.get("up")),
                hyst=_fmt(row.get("hysteresis")),
                reps_used=row.get("reps_used", ""),
                rom_p75=_fmt(row.get("rom_p75")),
                confidence=row.get("confidence", ""),
                notes=notes,
            )
        )

    grouped = {
        "needs_revalidation": [],
        "needs_trajectory_metric": [],
        "unstable": [],
        "fallback": [],
        "provisional": [],
        "static_duration": [],
    }
    for row in metrics_rows:
        status = row.get("validation_status", "")
        if status in grouped:
            grouped[status].append(row)

    lines += ["", "## Kasus belum tervalidasi penuh"]
    labels = {
        "needs_revalidation": "Needs revalidation (video belum lengkap)",
        "needs_trajectory_metric": "Needs trajectory metric (sudut tidak cukup)",
        "unstable": "Unstable (tidak stabil lintas smoothing)",
        "fallback": "Fallback (target tidak terpenuhi persis)",
        "provisional": "Provisional (video pendek / threshold rendah)",
        "static_duration": "Static duration (target durasi, bukan hasil)",
    }
    any_case = False
    for status, title in labels.items():
        items = grouped[status]
        if not items:
            continue
        any_case = True
        lines.append(f"### {title}")
        for row in items:
            lines.append(f"- `{row.get('movement_id', '')}` - {row.get('notes', '')}")
        lines.append("")
    if not any_case:
        lines.append("- Tidak ada.")

    lines += [
        "",
        "## Langkah berikutnya",
        "1. Buka plot di `output/calibration/curves/` dan validasi posisi tiap rep (report ada di calibration/report/).",
        "2. Konfirmasi `calibration/labels.csv` (target per-sisi + status).",
        "3. Tunggu ACC sebelum menulis konfigurasi gerakan Python.",
        "",
    ]
    SUMMARY_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Kalibrasi threshold gerakan dari video di data/."
    )
    parser.add_argument(
        "--only",
        metavar="MOVEMENT_ID",
        help="proses hanya movement_id tertentu (hasil di-merge ke report/labels)",
    )
    args = parser.parse_args()

    _ensure_dirs()
    rows = read_manifest(MANIFEST_PATH)
    if args.only:
        rows = [row for row in rows if row.movement_id == args.only]
        if not rows:
            print(f"movement_id tidak ditemukan di manifest: {args.only}")
            return 1

    # Baca report lama hanya untuk mode --only (merge subset). Full run
    # harus otoritatif: baris movement yang sudah dihapus dari manifest
    # tidak boleh muncul lagi dari report lama.
    existing_metrics: dict[str, dict] = {}
    if args.only and REPORT_PATH.exists():
        with REPORT_PATH.open("r", encoding="utf-8-sig", newline="") as f:
            for raw in csv.DictReader(f):
                existing_metrics[raw.get("file", "")] = raw

    labels = read_labels(LABELS_PATH)
    estimator = PoseEstimator()
    metrics_rows: list[dict] = []
    timestamp_offset = 0

    try:
        for i, row in enumerate(rows, start=1):
            path = ROOT / "data" / row.file
            if not path.exists():
                print(f"[{i}/{len(rows)}] SKIP missing: {row.file}")
                metrics_rows.append(
                    {
                        "file": row.file,
                        "movement_id": row.movement_id,
                        "group": row.group,
                        "status": "missing",
                        "notes": "File tidak ditemukan",
                    }
                )
                continue

            print(f"[{i}/{len(rows)}] {row.movement_id} <- {row.file}")
            mode = "static" if row.file in STATIC_MODE_FILES else "video"
            print(f"    mode={mode}")
            try:
                series, timestamp_offset = extract_video(
                    estimator, row, timestamp_offset
                )
                save_series_csv(series)
                save_review_frames(row, series)

                label = labels.get(row.file)
                targets = {
                    "L": _parse_int(label.expected_reps_left) if label else None,
                    "R": _parse_int(label.expected_reps_right) if label else None,
                }
                target_hold: Optional[float] = None
                if label and label.target_duration_sec:
                    try:
                        target_hold = float(label.target_duration_sec)
                    except ValueError:
                        target_hold = None
                if target_hold is None:
                    target_hold = TARGET_HOLD_SEC.get(row.movement_id)

                if row.exercise_type == "static":
                    side = choose_side(series.left, series.right)
                    valid_n, _ = _side_stats(
                        series.left if side == "L" else series.right
                    )
                else:
                    sides = analyze_both_sides(row, series)
                    side = choose_dynamic_side(row, sides)
                    valid_n = sides[side]["valid_n"]

                valid_ratio = valid_n / series.total if series.total else 0.0
                detection_ratio = (
                    series.detection / series.total if series.total else 0.0
                )

                base = {
                    "file": row.file,
                    "movement_id": row.movement_id,
                    "group": row.group,
                    "status": row.status,
                    "exercise_type": row.exercise_type,
                    "camera_angle_current": row.camera_angle_current,
                    "camera_angle_target": row.camera_angle_target,
                    "side": side,
                    "valid_ratio": round(valid_ratio, 4),
                    "detection_ratio": round(detection_ratio, 4),
                    "expected_reps": row.expected_reps,
                    "expected_reps_left": (
                        label.expected_reps_left if label else ""
                    ),
                    "expected_reps_right": (
                        label.expected_reps_right if label else ""
                    ),
                    "target_hold_sec": (
                        f"{target_hold:.1f}" if target_hold is not None else ""
                    ),
                    "hysteresis": "",
                    "smooth_window": "",
                    "match_left": "",
                    "match_right": "",
                    "stable_all_smooth": "",
                    "margin_deg": "",
                    "min_gap_deg": "",
                    "min_rep_dur_sec": "",
                    "min_rep_rom_deg": "",
                    "validation_status": "",
                    "false_positive_check": "",
                    "validated_rep_times_sec": "",
                    "base_notes": _merge_notes(
                        row.notes, label.notes if label else ""
                    ),
                }
                base["notes"] = base["base_notes"]

                if row.exercise_type == "static":
                    analysis = analyze_static(
                        series.left if side == "L" else series.right,
                        series.sample_fps,
                    )
                    base.update(
                        {
                            "separation": "",
                            "down": "",
                            "up": "",
                            "reps_left": "",
                            "reps_right": "",
                            "reps_used": "",
                            "rom_p75": "",
                            "mean_rep_sec": "",
                            "consistency": "",
                            "hold_sec": _fmt(analysis["hold_sec"]),
                            "validation_status": FORCED_STATUS.get(
                                row.movement_id, "static_duration"
                            ),
                            "false_positive_check": "n/a (static)",
                        }
                    )
                    base["confidence"] = confidence_for(row, base)
                    metrics_rows.append(base)

                    if row.status not in SKIP_STATUSES:
                        out = CURVES_DIR / f"{row.movement_id}__{Path(row.file).stem}__{side}.png"
                        plot_static(row, series, side, analysis, out)
                    continue

                grid = grid_search_movement(row, series, targets)
                if grid is not None:
                    analyses = grid["analyses"]
                    validated = [
                        s for s in ("L", "R") if targets.get(s) is not None
                    ]
                    if validated:
                        side = max(
                            validated,
                            key=lambda s: (
                                targets[s] or 0,
                                analyses[s]["reps"] if analyses[s] else -1,
                            ),
                        )
                    if analyses.get(side) is None:
                        side = next(
                            (s for s in ("L", "R") if analyses.get(s) is not None),
                            side,
                        )
                    chosen = analyses[side]
                    if chosen is None or chosen["reps"] == 0:
                        base.update(
                            {
                                "separation": "",
                                "down": round(grid["down"], 2),
                                "up": round(grid["up"], 2),
                                "hysteresis": grid["hysteresis"],
                                "smooth_window": grid["smooth_window"],
                                "reps_left": (
                                    analyses["L"]["reps"] if analyses["L"] else ""
                                ),
                                "reps_right": (
                                    analyses["R"]["reps"] if analyses["R"] else ""
                                ),
                                "reps_used": "",
                                "rom_p75": "",
                                "mean_rep_sec": "",
                                "consistency": "",
                                "hold_sec": "",
                                "validation_status": grid["validation_status"],
                                "false_positive_check": grid[
                                    "false_positive_check"
                                ],
                                "confidence": "C-provisional",
                                "notes": (
                                    base["notes"] + "; tidak ada repetisi valid"
                                ).strip("; "),
                            }
                        )
                        metrics_rows.append(base)
                        continue

                    arr = _valid_array(
                        series.left if side == "L" else series.right
                    )
                    valid = arr[~np.isnan(arr)]
                    separation = (
                        float(np.percentile(valid, 90) - np.percentile(valid, 10))
                        if len(valid) >= 2
                        else 0.0
                    )
                    thresholds = {
                        "up": grid["up"],
                        "down": grid["down"],
                        "separation": separation,
                    }
                    rep_time_bits = []
                    for s in ("L", "R"):
                        times = grid["rep_times"].get(s, [])
                        rep_time_bits.append(
                            f"{s}:"
                            + (
                                ",".join(f"{t:.1f}" for t in times)
                                if times
                                else "-"
                            )
                        )
                    smooth_bits = " ".join(
                        f"s{sm}="
                        + "/".join(
                            f"{s}{grid['smooth_counts'].get(sm, {}).get(s, '?')}"
                            for s in ("L", "R")
                        )
                        for sm in GRID_SMOOTH_WINDOWS
                        if sm in grid["smooth_counts"]
                    )
                    base.update(
                        {
                            "side": side,
                            "separation": round(separation, 2),
                            "down": round(grid["down"], 2),
                            "up": round(grid["up"], 2),
                            "hysteresis": grid["hysteresis"],
                            "smooth_window": grid["smooth_window"],
                            "reps_left": (
                                analyses["L"]["reps"] if analyses["L"] else ""
                            ),
                            "reps_right": (
                                analyses["R"]["reps"] if analyses["R"] else ""
                            ),
                            "reps_used": chosen["reps"],
                            "rom_p75": (
                                round(chosen["rom_p75"], 2)
                                if chosen["rom_p75"] is not None
                                else ""
                            ),
                            "mean_rep_sec": (
                                round(chosen["mean_rep_sec"], 2)
                                if chosen["mean_rep_sec"] is not None
                                else ""
                            ),
                            "consistency": (
                                round(chosen["consistency"], 4)
                                if chosen["consistency"] is not None
                                else ""
                            ),
                            "hold_sec": "",
                            "match_left": (
                                ""
                                if grid["match"].get("L") is None
                                else ("yes" if grid["match"]["L"] else "no")
                            ),
                            "match_right": (
                                ""
                                if grid["match"].get("R") is None
                                else ("yes" if grid["match"]["R"] else "no")
                            ),
                            "stable_all_smooth": (
                                "yes" if grid["stable"] else "no"
                            ),
                            "margin_deg": (
                                round(grid["margin"], 2)
                                if grid["margin"] is not None
                                else ""
                            ),
                            "min_gap_deg": round(grid["min_gap"], 2),
                            "min_rep_dur_sec": (
                                round(grid["min_dur"], 2)
                                if grid["min_dur"] is not None
                                else ""
                            ),
                            "min_rep_rom_deg": (
                                round(grid["min_rom"], 2)
                                if grid["min_rom"] is not None
                                else ""
                            ),
                            "validation_status": grid["validation_status"],
                            "false_positive_check": grid["false_positive_check"],
                            "validated_rep_times_sec": " | ".join(rep_time_bits),
                        }
                    )
                    status_note = f"status={grid['validation_status']}; {smooth_bits}"
                    base["notes"] = (
                        base["notes"] + "; " + status_note
                    ).strip("; ")
                    base["confidence"] = confidence_for(row, base)
                    metrics_rows.append(base)

                    out = CURVES_DIR / f"{row.movement_id}__{Path(row.file).stem}__{side}.png"
                    plot_dynamic(
                        row,
                        series,
                        side,
                        thresholds,
                        chosen,
                        out,
                        validation_status=grid["validation_status"],
                        expected=targets.get(side),
                    )
                    continue

                side_info = sides[side]
                thresholds = side_info["thresholds"]
                chosen = side_info["analysis"]
                left_analysis = sides["L"]["analysis"]
                right_analysis = sides["R"]["analysis"]

                if thresholds is None or chosen is None:
                    base.update(
                        {
                            "separation": "",
                            "down": "",
                            "up": "",
                            "reps_left": (
                                left_analysis["reps"] if left_analysis else ""
                            ),
                            "reps_right": (
                                right_analysis["reps"] if right_analysis else ""
                            ),
                            "reps_used": "",
                            "rom_p75": "",
                            "mean_rep_sec": "",
                            "consistency": "",
                            "hold_sec": "",
                            "validation_status": "fallback",
                            "confidence": "C-provisional",
                            "notes": (row.notes + "; sudut tidak cukup").strip("; "),
                        }
                    )
                    metrics_rows.append(base)
                    continue

                base.update(
                    {
                        "separation": round(thresholds["separation"], 2),
                        "down": round(thresholds["down"], 2),
                        "up": round(thresholds["up"], 2),
                        "reps_left": left_analysis["reps"] if left_analysis else "",
                        "reps_right": (
                            right_analysis["reps"] if right_analysis else ""
                        ),
                        "reps_used": chosen["reps"],
                        "rom_p75": (
                            round(chosen["rom_p75"], 2)
                            if chosen["rom_p75"] is not None
                            else ""
                        ),
                        "mean_rep_sec": (
                            round(chosen["mean_rep_sec"], 2)
                            if chosen["mean_rep_sec"] is not None
                            else ""
                        ),
                        "consistency": (
                            round(chosen["consistency"], 4)
                            if chosen["consistency"] is not None
                            else ""
                        ),
                        "hold_sec": "",
                        "validation_status": "fallback",
                    }
                )
                base["confidence"] = confidence_for(row, base)
                metrics_rows.append(base)

                out = CURVES_DIR / f"{row.movement_id}__{Path(row.file).stem}__{side}.png"
                plot_dynamic(row, series, side, thresholds, chosen, out)

            except Exception as exc:  # noqa: BLE001
                print(f"  GAGAL: {type(exc).__name__}: {exc}")
                metrics_rows.append(
                    {
                        "file": row.file,
                        "movement_id": row.movement_id,
                        "group": row.group,
                        "status": "error",
                        "notes": f"{type(exc).__name__}: {exc}",
                    }
                )
    finally:
        estimator.close()

    # Merge hasil --only ke report/labels lama; hasil baru menimpa yang lama.
    if existing_metrics:
        fresh_files = {row["file"] for row in metrics_rows if row.get("file")}
        merged = [
            row
            for file, row in existing_metrics.items()
            if file not in fresh_files
        ]
        merged.extend(metrics_rows)
        metrics_rows = merged

    write_report(metrics_rows)
    write_labels(metrics_rows)
    if args.only:
        # Summary penuh tidak valid dari subset; skip regenerasi.
        print("Summary di-skip karena --only (merge ke report/labels saja).")
    else:
        write_summary(metrics_rows)
    sheets = build_contact_sheets(rows if args.only else read_manifest(MANIFEST_PATH))

    print("\nSelesai.")
    print(f"- Report : {REPORT_PATH}")
    if not args.only:
        print(f"- Summary: {SUMMARY_PATH}")
    print(f"- Labels : {LABELS_PATH}")
    print(f"- Curves : {CURVES_DIR}")
    print(f"- Review : {REVIEW_DIR}")
    print(f"- Contact sheets: {len(sheets)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
