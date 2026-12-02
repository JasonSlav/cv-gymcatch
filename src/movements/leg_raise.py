"""
Konfigurasi gerakan LEG RAISE (angkat kaki dari telentang).

Sudut yang dianalisis: sudut pinggul (shoulder → hip → knee). Kamera: samping.
Kaki lurus diangkat dari lantai (~172°) hingga tegak (~110°); ROM besar.

Threshold PROVISIONAL pra-kalibrasi: estimasi geometri posisi (pola glute
bridge). Wajib kalibrasi video berlabel sebelum dipakai final.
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

    # PROVISIONAL pra-kalibrasi: kaki di lantai ~172°, kaki tegak ~110°.
    up_threshold=172.0,
    down_threshold=110.0,
    hysteresis=5.0,
    smooth_window=5,

    # PROVISIONAL: selaras good_rom_deg, bukan standar ROM ideal/klinis.
    rom_reference=55.0,

    feedback_rules=FeedbackRules(
        deep_rom_deg=35.0,
        good_rom_deg=55.0,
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

    calibration_status="provisional",
    calibration_note=(
        "PROVISIONAL pra-kalibrasi: threshold estimasi geometri posisi "
        "(bukan hasil grid search). Wajib kalibrasi video berlabel side-view "
        "sebelum threshold dipakai final."
    ),
)
