"""
Konfigurasi gerakan SINGLE-LEG GLUTE BRIDGE (satu kaki).

Sudut yang dianalisis: sudut pinggul (shoulder → hip → knee). Kamera: samping.
Varian keseimbangan dari glute bridge; sudut & threshold identik.

Threshold PROVISIONAL: menyalin glute bridge (exact_match Fase B, 160/155).
Wajib kalibrasi video berlabel sebelum dipakai final.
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

    # PROVISIONAL: menyalin glute bridge (exact_match Fase B).
    up_threshold=160.0,
    down_threshold=155.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 glute bridge (video single-leg belum ada).
    rom_reference=57.19,

    feedback_rules=FeedbackRules(
        deep_rom_deg=35.0,
        good_rom_deg=57.0,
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

    calibration_status="provisional",
    calibration_note=(
        "PROVISIONAL: threshold menyalin glute bridge (exact_match Fase B; "
        "bukan hasil grid search video sendiri). Video kalibrasi pertama "
        "GAGAL — pinggul tidak pernah terangkat (sudut 75-87°, video 5.2 "
        "dtk, status butuh_rekaman_ulang). Wajib kalibrasi video berlabel "
        "(bridge penuh 3-5 rep) sebelum threshold dipakai final."
    ),
)
