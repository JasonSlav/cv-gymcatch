"""
Konfigurasi gerakan PUSH-UP CLOSE GRIP (hasil kalibrasi Fase A + B2).

Sudut yang dianalisis: sudut siku (shoulder → elbow → wrist). Kamera: samping.

Status EXACT MATCH Fase B2 (n=2): video-2 L3/3 exact di smooth 3/5/7
(155/105, margin 13.48°); video-1 (150/75) L3 unstable di Fase A.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

PUSHUP_CLOSE_GRIP_CONFIG = MovementConfig(
    name="pushup_close_grip",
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

    # Hasil kalibrasi Fase B2 video-2 (grid search h5/s5): turun ~105°,
    # naik ~155°.
    up_threshold=155.0,
    down_threshold=105.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 video-2.
    rom_reference=86.2,

    feedback_rules=FeedbackRules(
        deep_rom_deg=65.0,
        good_rom_deg=90.0,
        low_rom="Kedalaman push-up close grip kurang. Turunkan dada lebih dalam.",
        good_rom="Kedalaman push-up close grip sudah sangat baik.",
        low_consistency=(
            "Gerakan push-up close grip kurang konsisten. "
            "Jaga tempo turun-naik."
        ),
        low_stability=(
            "Pinggul terlalu banyak bergoyang. "
            "Kencangkan core dan jaga siku dekat badan."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B2 n=2: video-2 L3/3 exact di smooth 3/5/7 (155/105, margin "
        "13.48°, konsistensi 0.89); video-1 L3 unstable di band lama "
        "150/75 (Fase A). Sisi kanan video-2 gagal track (download)."
    ),
)
