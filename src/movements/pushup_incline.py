"""
Konfigurasi gerakan PUSH-UP INCLINE (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut siku (shoulder → elbow → wrist). Kamera: samping.

Status EXACT MATCH (kalibrasi side-view, 1 video, B-provisional): 3/3 rep
kiri exact di smooth 3/5/7. Threshold side-view tidak dipindahkan ke
config front tanpa video kalibrasi front.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

PUSHUP_INCLINE_CONFIG = MovementConfig(
    name="pushup_incline",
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
    up_threshold=160.0,
    down_threshold=80.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=120.08,

    feedback_rules=FeedbackRules(
        deep_rom_deg=80.0,
        good_rom_deg=110.0,
        low_rom="Kedalaman incline push-up kurang. Turunkan dada lebih dalam.",
        good_rom="Kedalaman incline push-up sudah sangat baik.",
        low_consistency=(
            "Gerakan incline push-up kurang konsisten. "
            "Jaga tempo turun-naik."
        ),
        low_stability=(
            "Pinggul terlalu banyak bergoyang. "
            "Kencangkan core dan jaga torso lurus."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase A: L3 exact di smooth 3/5/7 (B-provisional, 1 video side-view)."
    ),
)
