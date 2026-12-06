"""
Pipeline end-to-end modular: video → pose → sudut → rep → visualisasi.

Modul ini adalah satu-satunya tempat orkestrasi. Ia bergantung pada
modul-modul di src/, tapi TIDAK menyentuh MediaPipe/OpenCV secara langsung
(kecuali VideoWriter untuk output).

Dipakai oleh:
- run_squat.py (CLI wrapper)
- app.py (Streamlit wrapper) — sesi berikutnya
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional, Sequence

import cv2

from src.metrics import (
    DEFAULT_DOWN_THRESHOLD,
    DEFAULT_HYSTERESIS,
    DEFAULT_SMOOTH_WINDOW,
    DEFAULT_UP_THRESHOLD,
    METRIC_SCHEMA_VERSION,
    MIN_REPS_FOR_CONSISTENCY,
    RepCountResult,
    compute_consistency,
    compute_isometric_score,
    compute_movement_control,
    compute_rom,
    compute_stability_proxy,
    count_reps,
    extract_rep_curves,
    generate_rule_based_feedback,
    measure_hold,
    measure_position_sequence,
)
from src.movements import get_movement_config
from src.movements.base import MovementConfig
from src.pose_estimator import (
    PoseEstimator,
    PoseEstimatorError,
    angle_from_landmarks,
)
from src.report import (
    JOINT_ANGLE_CSV,
    JOINT_ANGLE_PNG,
    choose_display_series,
    format_summary_text,
    write_angles_csv,
)
from src.video_io import (
    DEFAULT_OUTPUT_FOURCC,
    VideoIOError,
    VideoMeta,
    iter_frames_timestamped,
    read_meta,
)
from src.visualize import (
    draw_angle_label,
    draw_pose_on_frame,
    plot_angle_series,
)


DEFAULT_MODEL_PATH = Path("models/pose_landmarker_full.task")
DEFAULT_MIN_VISIBILITY = 0.5
PROGRESS_EVERY_N_FRAMES = 30
MAX_OUTPUT_WIDTH = 1280
OUTPUT_FRAME_STRIDE = 2
MIN_FPS_FOR_DECIMATION = 2.0


class PipelineError(Exception):
    """Error di level orkestrasi pipeline."""


@dataclass
class SideAnalysis:
    """Hasil analisis satu sisi tubuh."""

    side: str
    valid_frames: int
    rep_count: int
    rom: Optional[float]
    consistency: Optional[float]
    rep_result: RepCountResult

    def to_dict(self) -> dict:
        return {
            "side": self.side,
            "valid_frames": self.valid_frames,
            "rep_count": self.rep_count,
            "rom": self.rom,
            "consistency": self.consistency,
        }


@dataclass
class AnalysisResult:
    """Hasil lengkap satu analisis video."""

    meta: VideoMeta
    left_angles: list
    right_angles: list
    left_analysis: SideAnalysis
    right_analysis: SideAnalysis
    display_mode: str  # "both" | "left" | "right" | "none"
    annotated_video_path: Path
    csv_path: Path
    plot_path: Optional[Path]
    summary_path: Path
    summary_text: str
    process_sec: float
    stability: float
    score: Optional[float]
    score_label: str
    feedback_list: list[str]
    sample_frames: list[Path] = field(default_factory=list)
    movement_type: str = "squat"
    exercise_type: str = "dynamic"
    duration_sec: float = 0.0
    movement_control: Optional[float] = None
    movement_control_details: Optional[dict] = None
    metric_kind: str = "reps"
    metric_details: Optional[dict] = None
    score_side: Optional[str] = None


def analyze_side(
    angles: Sequence[Optional[float]],
    side_name: str,
    up_threshold: float = DEFAULT_UP_THRESHOLD,
    down_threshold: float = DEFAULT_DOWN_THRESHOLD,
    hysteresis: float = DEFAULT_HYSTERESIS,
    smooth_window: int = DEFAULT_SMOOTH_WINDOW,
) -> SideAnalysis:
    """
    Hitung rep count, ROM, consistency untuk satu sisi.

    Murni — bisa di-unit-test tanpa video atau model.
    Threshold dari konfigurasi gerakan (default: squat).

    Smoothing hanya terjadi di dalam `count_reps()` (sekali per sisi);
    fungsi ini tidak melakukan smoothing tambahan.
    """
    rep_result = count_reps(
        angles,
        up_threshold=up_threshold,
        down_threshold=down_threshold,
        hysteresis=hysteresis,
        smooth_window=smooth_window,
    )
    rom = compute_rom(angles)
    consistency = None
    if rep_result.count >= MIN_REPS_FOR_CONSISTENCY:
        curves = extract_rep_curves(angles, rep_result)
        consistency = compute_consistency(curves)
    return SideAnalysis(
        side=side_name,
        valid_frames=sum(1 for a in angles if a is not None),
        rep_count=rep_result.count,
        rom=rom,
        consistency=consistency,
        rep_result=rep_result,
    )


def _analyze_side_from_config(
    angles: Sequence[Optional[float]],
    side_name: str,
    config: MovementConfig,
) -> SideAnalysis:
    """analyze_side dengan seluruh parameter state machine dari config.

    Satu titik pemetaan MovementConfig → analyze_side → count_reps agar
    hysteresis & smooth_window config tidak bisa terlewat di jalur video.
    """
    return analyze_side(
        angles,
        side_name,
        config.up_threshold,
        config.down_threshold,
        hysteresis=config.hysteresis,
        smooth_window=config.smooth_window,
    )


def extract_sample_frames(
    video_path: Path,
    valley_idx: int,
    total_frames: int,
    output_dir: Path,
) -> list[Path]:
    """
    Ambil 3 frame sampel dari video hasil (start, mid/valley, end).

    Video hasil dicoba ditulis WebM/VP8 (diputar browser); bila fallback
    ke mp4v, frame JPG dipakai sebagai fallback tampilan web.

    Mengembalikan list path yang berhasil disimpan (boleh < 3; [] jika
    video tidak bisa dibuka).
    """
    output_dir = Path(output_dir)
    if total_frames <= 0:
        return []
    mid_idx = max(0, min(valley_idx, total_frames - 1))
    targets = (
        (0, "sample_start.jpg"),
        (mid_idx, "sample_mid.jpg"),
        (total_frames - 1, "sample_end.jpg"),
    )
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return []
    paths: list[Path] = []
    try:
        for idx, name in targets:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok:
                continue
            out_path = output_dir / name
            if cv2.imwrite(str(out_path), frame):
                paths.append(out_path)
    finally:
        cap.release()
    return paths


def analyze_video(
    video_path,
    model_path=DEFAULT_MODEL_PATH,
    output_dir="output",
    min_visibility: float = DEFAULT_MIN_VISIBILITY,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    movement_type: str = "squat_standard",
) -> AnalysisResult:
    """
    Jalankan pipeline end-to-end untuk satu video.

    Parameter
    ---------
    video_path : str | Path
    model_path : str | Path
        Path ke file model .task.
    output_dir : str | Path
        Folder output. Dibuat jika belum ada.
    min_visibility : float
        Ambang visibility landmark, default 0.5.
    progress_callback : callable | None
        Callback(done_frames, total_frames) dipanggil periodik. Error di
        callback tidak akan mematikan pipeline.
    movement_type : str
        Gerakan yang dianalisis (lihat src/movements/). Default "squat".

    Returns
    -------
    AnalysisResult

    Raises
    ------
    PipelineError
        Jika baca video, inisialisasi pose, atau tulis video gagal.
    """
    t0 = time.time()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # --- Baca metadata ---
    try:
        meta = read_meta(video_path)
    except VideoIOError as e:
        raise PipelineError(str(e)) from e

    # Dimensi efektif: bila frame diputar (video portrait dari HP),
    # lebar/tinggi bertukar — dipakai writer & normalisasi sudut.
    if meta.rotation in (90, -90, 270):
        eff_w, eff_h = meta.height, meta.width
    else:
        eff_w, eff_h = meta.width, meta.height

    if eff_w > MAX_OUTPUT_WIDTH:
        scale = MAX_OUTPUT_WIDTH / eff_w
        out_w = MAX_OUTPUT_WIDTH
        out_h = max(2, int(round(eff_h * scale)))
    else:
        out_w = eff_w
        out_h = eff_h
    out_w -= out_w % 2
    out_h -= out_h % 2
    frame_stride = (
        OUTPUT_FRAME_STRIDE if meta.fps >= MIN_FPS_FOR_DECIMATION else 1
    )
    output_fps = meta.fps / frame_stride

    # --- Konfigurasi gerakan (config-driven; dipilih user via Card Selection) ---
    try:
        config = get_movement_config(movement_type)
    except ValueError as e:
        raise PipelineError(str(e)) from e

    # --- Siapkan VideoWriter ---
    # Coba WebM/VP8 agar bisa diputar langsung di browser; fallback ke
    # mp4v (+ ekstensi .mp4) bila codec VP8 tidak tersedia.
    annotated_path = output_dir / "squat_annotated.webm"
    writer = cv2.VideoWriter(
        str(annotated_path),
        cv2.VideoWriter_fourcc(*DEFAULT_OUTPUT_FOURCC),
        output_fps,
        (out_w, out_h),
    )
    if not writer.isOpened():
        annotated_path = output_dir / "squat_annotated.mp4"
        writer = cv2.VideoWriter(
            str(annotated_path),
            cv2.VideoWriter_fourcc(*"mp4v"),
            output_fps,
            (out_w, out_h),
        )
    if not writer.isOpened():
        raise PipelineError(f"Gagal membuat VideoWriter untuk {annotated_path}")

    # --- Inisialisasi estimator ---
    try:
        estimator = PoseEstimator(model_path=model_path)
    except PoseEstimatorError as e:
        writer.release()
        raise PipelineError(str(e)) from e

    left_angles: list = []
    right_angles: list = []
    timestamps_sec: list = []
    landmarks_history: list = []
    written_frames = 0

    try:
        with estimator:
            for idx, frame, msec in iter_frames_timestamped(
                video_path, rotate=meta.rotation
            ):
                # Timestamp asli kontainer (POS_MSEC) — benar untuk VFR.
                # Fallback ke formula frame/fps bila kontainer tanpa PTS.
                if msec > 0:
                    timestamp_ms = int(round(msec))
                else:
                    timestamp_ms = (
                        int(idx / meta.fps * 1000) if meta.fps > 0 else idx * 33
                    )
                timestamps_sec.append(timestamp_ms / 1000.0)
                result = estimator.detect(frame, timestamp_ms)
                landmarks_history.append(result.landmarks)

                if frame.shape[1] != out_w or frame.shape[0] != out_h:
                    frame = cv2.resize(
                        frame, (out_w, out_h), interpolation=cv2.INTER_AREA
                    )

                left_a = right_a = None
                if result.detected:
                    lm = result.landmarks
                    left_a = angle_from_landmarks(
                        lm[config.parent_idx], lm[config.joint_idx],
                        lm[config.child_idx],
                        eff_w, eff_h, min_visibility,
                    )
                    right_a = angle_from_landmarks(
                        lm[config.right_parent_idx], lm[config.right_joint_idx],
                        lm[config.right_child_idx],
                        eff_w, eff_h, min_visibility,
                    )

                    draw_pose_on_frame(frame, lm, inplace=True)
                    if left_a is not None:
                        draw_angle_label(
                            frame, f"L {config.joint_name}: {left_a:.1f}", (20, 40),
                            color=(0, 255, 0),
                        )
                    if right_a is not None:
                        draw_angle_label(
                            frame, f"R {config.joint_name}: {right_a:.1f}", (20, 80),
                            color=(0, 128, 255),
                        )

                left_angles.append(left_a)
                right_angles.append(right_a)
                if idx % frame_stride == 0:
                    writer.write(frame)
                    written_frames += 1

                if progress_callback is not None and (
                    (idx + 1) % PROGRESS_EVERY_N_FRAMES == 0
                    or (idx + 1) == meta.frame_count
                ):
                    try:
                        progress_callback(idx + 1, meta.frame_count)
                    except Exception:
                        # callback error tidak boleh mematikan pipeline
                        pass
    finally:
        writer.release()

    # --- Analisis (threshold + hysteresis + smoothing dari konfigurasi) ---
    left_analysis = _analyze_side_from_config(left_angles, "kiri", config)
    right_analysis = _analyze_side_from_config(right_angles, "kanan", config)

    # --- Sampel frame (cadangan tampilan web bila video WebM gagal diputar) ---
    valley_idx = (
        left_analysis.rep_result.reps[0].valley_idx
        if left_analysis.rep_result.reps
        else meta.frame_count // 2
    )
    sample_total = max(1, written_frames)
    sample_idx = min(valley_idx // frame_stride, sample_total - 1)
    sample_frames = extract_sample_frames(
        annotated_path, sample_idx, sample_total, output_dir
    )

    # --- Skor & feedback rule-based (prototype, bukan validasi klinis) ---
    stability = compute_stability_proxy(
        landmarks_history, meta.width, meta.height
    )
    duration_sec = meta.frame_count / meta.fps if meta.fps else 0.0
    primary = (
        left_analysis
        if left_analysis.rep_count >= right_analysis.rep_count
        else right_analysis
    )
    primary_angles = left_angles if primary is left_analysis else right_angles
    metric_kind = config.metric_kind
    metric_details: Optional[dict] = None
    score_side: Optional[str] = None

    if config.exercise_type == "static":
        score_info = compute_isometric_score(
            duration_sec, stability, config.target_duration_sec
        )
        for side in (left_analysis, right_analysis):
            side.rep_count = 0
            side.consistency = None
    elif metric_kind == "pairs":
        both_valid = (
            left_analysis.valid_frames > 0 and right_analysis.valid_frames > 0
        )
        pairs = (
            min(left_analysis.rep_count, right_analysis.rep_count)
            if both_valid
            else None
        )
        if both_valid:
            # Sisi pembatas (yang menentukan pairs) menjadi basis skor.
            score_side = (
                "kiri"
                if left_analysis.rep_count <= right_analysis.rep_count
                else "kanan"
            )
            basis = left_analysis if score_side == "kiri" else right_analysis
        else:
            basis = primary
        score_info = generate_rule_based_feedback(
            basis.rom,
            basis.consistency,
            stability,
            config.feedback_rules,
            config.rom_reference,
        )
        metric_details = {
            "schema_version": METRIC_SCHEMA_VERSION,
            "reps_left": left_analysis.rep_count,
            "reps_right": right_analysis.rep_count,
            "pairs": pairs,
            "pairs_reason": None if both_valid else "side_missing",
        }
    elif metric_kind == "hold":
        left_hold = measure_hold(
            left_angles,
            timestamps_sec,
            config.up_threshold,
            hysteresis=config.hysteresis,
            smooth_window=config.smooth_window,
        )
        right_hold = measure_hold(
            right_angles,
            timestamps_sec,
            config.up_threshold,
            hysteresis=config.hysteresis,
            smooth_window=config.smooth_window,
        )
        left_sec = left_hold["hold_sec"] if left_hold["hold_sec"] is not None else -1.0
        right_sec = (
            right_hold["hold_sec"] if right_hold["hold_sec"] is not None else -1.0
        )
        hold_side = "kiri" if left_sec >= right_sec else "kanan"
        chosen = left_hold if hold_side == "kiri" else right_hold
        chosen_analysis = (
            left_analysis if hold_side == "kiri" else right_analysis
        )
        score_info = {
            "score": None,
            "label": "Tidak dinilai",
            "feedback_list": [],
        }
        metric_details = {
            "schema_version": METRIC_SCHEMA_VERSION,
            "side": hold_side,
            "hold_sec": chosen["hold_sec"],
            "hold_total_sec": chosen["hold_total_sec"],
            "target_sec": config.target_duration_sec or None,
            "cycles": chosen_analysis.rep_count,
            "mean_angle": chosen["mean_angle"],
            "range_deg": chosen["range_deg"],
            "method": "shoulder_angle_2d",
            "provisional": True,
        }
    elif metric_kind == "sequence":
        seq = measure_position_sequence(
            primary_angles,
            timestamps_sec,
            config.position_bands,
            smooth_window=config.smooth_window,
        )
        score_info = {
            "score": None,
            "label": "Tidak dinilai",
            "feedback_list": [],
        }
        metric_details = {
            "schema_version": METRIC_SCHEMA_VERSION,
            "status": seq["status"],
            "positions": seq["positions"],
            "sequence_complete": seq["sequence_complete"],
            "bands_version": seq["bands_version"],
            "method": "shoulder_angle_2d",
            "provisional": True,
        }
    elif metric_kind == "revolutions":
        score_info = generate_rule_based_feedback(
            primary.rom,
            primary.consistency,
            stability,
            config.feedback_rules,
            config.rom_reference,
        )
        metric_details = {
            "schema_version": METRIC_SCHEMA_VERSION,
            "revolutions_left": left_analysis.rep_count,
            "revolutions_right": right_analysis.rep_count,
            "direction": "unknown",
            "method": "shoulder_angle_2d_proxy",
            "provisional": True,
        }
    else:
        score_info = generate_rule_based_feedback(
            primary.rom,
            primary.consistency,
            stability,
            config.feedback_rules,
            config.rom_reference,
        )

    # --- Movement control (diagnostik; tidak masuk skor total) ---
    movement_control = None
    movement_control_details = None
    if config.control_rules is not None:
        movement_control_details = compute_movement_control(
            primary_angles,
            timestamps_sec,
            primary.rep_result,
            config.control_rules,
            fps=meta.fps,
        )
        if movement_control_details is not None:
            movement_control = movement_control_details["score"]
            if movement_control < config.control_rules.min_good_control:
                score_info["feedback_list"].append(
                    config.control_rules.low_control
                )

    # --- CSV ---
    csv_path = output_dir / JOINT_ANGLE_CSV
    write_angles_csv(csv_path, left_angles, right_angles, joint_name=config.joint_name)

    # --- Plot ---
    mode, s1, s2 = choose_display_series(left_angles, right_angles)
    plot_path: Optional[Path] = None
    png_path = output_dir / JOINT_ANGLE_PNG
    try:
        if mode == "both":
            plot_angle_series(left_angles=s1, right_angles=s2, output_path=png_path)
            plot_path = png_path
        elif mode == "left":
            plot_angle_series(
                angles=s1, rep_result=left_analysis.rep_result,
                output_path=png_path,
            )
            plot_path = png_path
        elif mode == "right":
            plot_angle_series(
                angles=s2, rep_result=right_analysis.rep_result,
                output_path=png_path,
            )
            plot_path = png_path
    except ValueError:
        plot_path = None

    # --- Summary ---
    elapsed = time.time() - t0
    summary_text = format_summary_text(
        video_name=str(video_path),
        width=meta.width, height=meta.height, fps=meta.fps,
        frame_count=meta.frame_count, process_sec=elapsed,
        side_results=[left_analysis.to_dict(), right_analysis.to_dict()],
    )
    summary_path = output_dir / "summary.txt"
    summary_path.write_text(summary_text, encoding="utf-8")

    return AnalysisResult(
        meta=meta,
        left_angles=left_angles,
        right_angles=right_angles,
        left_analysis=left_analysis,
        right_analysis=right_analysis,
        display_mode=mode,
        annotated_video_path=annotated_path,
        csv_path=csv_path,
        plot_path=plot_path,
        summary_path=summary_path,
        summary_text=summary_text,
        process_sec=elapsed,
        stability=stability,
        score=score_info["score"],
        score_label=score_info["label"],
        feedback_list=score_info["feedback_list"],
        sample_frames=sample_frames,
        movement_type=config.name,
        exercise_type=config.exercise_type,
        duration_sec=duration_sec,
        movement_control=movement_control,
        movement_control_details=movement_control_details,
        metric_kind=metric_kind,
        metric_details=metric_details,
        score_side=score_side,
    )
