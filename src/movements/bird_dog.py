"""
Konfigurasi gerakan BIRD DOG (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut pinggul (shoulder → hip → knee). Kamera: samping.

Status NEEDS_REVALIDATION: target ideal 2/2 rep, tetapi rep ke-2 kiri tidak
selesai (video berakhir sebelum kembali ke posisi awal). Perlu rekaman ulang.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

BIRD_DOG_CONFIG = MovementConfig(
    name="bird_dog",
    joint_name="hip",
    camera_angle="side",

    # Kiri: shoulder(11) → hip(23) → knee(25)
    parent_idx=11,
    joint_idx=23,
    child_idx=25,

    # Kanan: shoulder(12) → hip(24) → knee(26)
    right_parent_idx=12,
    right_joint_idx=24,
    right_child_idx=26,

    # Hasil kalibrasi Fase A (grid search h5/s5)
    up_threshold=150.0,
    down_threshold=120.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=68.64,

    feedback_rules=FeedbackRules(
        deep_rom_deg=45.0,
        good_rom_deg=60.0,
        low_rom="Extensi pinggul kurang. Angkat kaki setinggi torso.",
        good_rom="Extensi pinggul sudah sangat baik.",
        low_consistency=(
            "Gerakan bird dog kurang konsisten. "
            "Jaga tempo angkat-turun dan posisi torso."
        ),
        low_stability=(
            "Pinggul terlalu banyak bergoyang. "
            "Jaga torso tetap sejajar lantai."
        ),
    ),

    metric_kind="pairs",

    calibration_status="needs_revalidation",
    calibration_note=(
        "Fase A: L1/R2 (target ideal 2/2); rep ke-2 kiri tidak selesai karena "
        "video berakhir. Perlu rekaman ulang sebelum klaim valid."
    ),
)
