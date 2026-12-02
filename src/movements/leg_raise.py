"""
Konfigurasi gerakan LEG RAISE (angkat kaki dari telentang).

Sudut yang dianalisis: sudut pinggul (shoulder → hip → knee). Kamera: samping.
Kaki lurus diangkat dari lantai (~172°) hingga tegak (~110°); ROM besar.

Threshold EXACT MATCH Fase B2 (n=1): L2/2 stabil di smooth 3/5/7, margin
17.32°. ROM besar (~97°).
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

LEG_RAISE_CONFIG = MovementConfig(
    name="leg_raise",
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

    # Hasil kalibrasi Fase B2 (grid search h5/s5): kaki di lantai ~160°,
    # kaki terangkat ~100°.
    up_threshold=160.0,
    down_threshold=100.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 hasil kalibrasi.
    rom_reference=97.36,

    feedback_rules=FeedbackRules(
        deep_rom_deg=60.0,
        good_rom_deg=97.0,
        low_rom="Ketinggian leg raise kurang. Angkat kaki lebih tinggi ke atas.",
        good_rom="Ketinggian leg raise sudah sangat baik.",
        low_consistency=(
            "Gerakan leg raise kurang konsisten. "
            "Jaga tempo naik-turun kaki."
        ),
        low_stability=(
            "Pinggul terlalu banyak terangkat. "
            "Jaga pinggul tetap menempel lantai."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B2 (n=1): L2/2 exact di smooth 3/5/7; ROM ~97°, gap 60°, "
        "margin 17.32°. Hysteresis 5° & smoothing 5 dipertahankan."
    ),
)
