"""
Konfigurasi gerakan SINGLE-LEG GLUTE BRIDGE (satu kaki).

Sudut yang dianalisis: sudut pinggul (shoulder → hip → knee). Kamera: samping.
Varian keseimbangan dari glute bridge; sudut & threshold identik.

Threshold EXACT MATCH Fase B2 (percobaan 2, n=1): R2/2 stabil di smooth
3/5/7, margin 12.39°. Video pertama gagal (pinggul tak terangkat);
percobaan 2 valid (puncak ~155°, dasar ~145°).
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

SINGLE_LEG_GLUTE_BRIDGE_CONFIG = MovementConfig(
    name="single_leg_glute_bridge",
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

    # Hasil kalibrasi Fase B2 (percobaan 2, grid search h5/s5): dasar ~145°,
    # puncak ~155°.
    up_threshold=155.0,
    down_threshold=145.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 hasil kalibrasi.
    rom_reference=43.23,

    feedback_rules=FeedbackRules(
        deep_rom_deg=30.0,
        good_rom_deg=43.0,
        low_rom=(
            "Ketinggian single-leg glute bridge kurang. "
            "Angkat pinggul lebih tinggi."
        ),
        good_rom="Ketinggian single-leg glute bridge sudah sangat baik.",
        low_consistency=(
            "Gerakan single-leg glute bridge kurang konsisten. "
            "Jaga tempo naik-turun pinggul."
        ),
        low_stability=(
            "Tubuh bergoyang. "
            "Pegang penyangga & jaga keseimbangan."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B2 percobaan 2 (n=1): R2/2 exact di smooth 3/5/7; ROM ~43°, "
        "gap 10°, margin 12.39°. Video pertama gagal (pinggul tak "
        "terangkat); percobaan 2 valid (pinggul naik 136-168°). H5/S5 wajib."
    ),
)
