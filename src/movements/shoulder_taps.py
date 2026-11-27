"""
Konfigurasi gerakan SHOULDER TAPS (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut bahu (hip → shoulder → elbow). Kamera: depan.

Status NEEDS_TRAJECTORY_METRIC: target 5/6 hanya tercapai di smooth 5 dengan
margin <1 derajat; smooth 3 = 7/7 dan smooth 7 = 4/5. Sudut bahu proyeksi 2D
tidak cukup — perlu metrik lintasan pergelangan tangan. Bukan produksi.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

SHOULDER_TAPS_CONFIG = MovementConfig(
    name="shoulder_taps",
    joint_name="shoulder",
    camera_angle="front",

    # Kiri: hip(23) → shoulder(11) → elbow(13)
    parent_idx=23,
    joint_idx=11,
    child_idx=13,

    # Kanan: hip(24) → shoulder(12) → elbow(14)
    right_parent_idx=24,
    right_joint_idx=12,
    right_child_idx=14,

    # Hasil kalibrasi Fase A (grid search h5/s5)
    up_threshold=43.0,
    down_threshold=36.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=22.62,

    feedback_rules=FeedbackRules(
        deep_rom_deg=15.0,
        good_rom_deg=20.0,
        low_rom="Gerakan tap bahu terlalu kecil.",
        good_rom="Amplitudo tap bahu sudah sangat baik.",
        low_consistency=(
            "Gerakan shoulder taps kurang konsisten. "
            "Jaga tempo tap kiri-kanan."
        ),
        low_stability=(
            "Pinggul terlalu banyak bergoyang. "
            "Kencangkan core agar torso tetap stabil."
        ),
    ),

    calibration_status="needs_trajectory_metric",
    calibration_note=(
        "Fase A: L5/R6 hanya di smooth 5, margin 0.45°; s3=7/7, s7=4/5. "
        "Sudut bahu 2D tidak cukup — perlu wrist-trajectory. Bukan produksi."
    ),
)
