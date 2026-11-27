"""
Konfigurasi gerakan PLANK UP DOWN (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut siku (shoulder → elbow → wrist). Kamera: samping.

Status EXACT MATCH pada sisi kiri (5/5, smooth 3/5/7). Sisi kanan
undercount (4/5) dan serial kanan hanya ~87/173 frame valid — pada runtime
kenyataan hitungan kanan bisa lebih rendah. Tidak ada threshold per sisi.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

PLANK_UP_DOWN_CONFIG = MovementConfig(
    name="plank_up_down",
    joint_name="elbow",
    camera_angle="side",

    # Kiri: shoulder(11) → elbow(13) → wrist(15)
    parent_idx=11,
    joint_idx=13,
    child_idx=15,

    # Kanan: shoulder(12) → elbow(14) → wrist(16)
    right_parent_idx=12,
    right_joint_idx=14,
    right_child_idx=16,

    # Hasil kalibrasi Fase A (grid search h5/s5)
    up_threshold=155.0,
    down_threshold=90.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=97.34,

    feedback_rules=FeedbackRules(
        deep_rom_deg=45.0,
        good_rom_deg=60.0,
        low_rom="Transisi plank up-down kurang dalam. Turunkan siku lebih dekat lantai.",
        good_rom="Transisi plank up-down sudah sangat baik.",
        low_consistency=(
            "Gerakan plank up-down kurang konsisten. "
            "Jaga tempo turun-naik antara siku dan telapak."
        ),
        low_stability=(
            "Pinggul terlalu banyak bergoyang. "
            "Kencangkan core agar torso tetap sejajar."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase A: L5 exact di smooth 3/5/7; kanan 4/5 (serial kanan ~87/173 "
        "frame valid). B-provisional, 1 video side-view."
    ),
)
