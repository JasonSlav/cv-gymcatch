"""
Konfigurasi gerakan JUMP SQUAT.

Sudut yang dianalisis: sudut lutut (hip → knee → ankle). Kamera: samping.
Yang terukur = repetisi dari sudut lutut (pola squat); lompatan vertikalnya
sendiri TIDAK diukur (butuh trajektori) — rep dihitung saat squat + mendarat.

Threshold PROVISIONAL: menyalin squat standard (160/100). Wajib kalibrasi
video berlabel sebelum dipakai final.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

JUMP_SQUAT_CONFIG = MovementConfig(
    name="jump_squat",
    joint_name="knee",
    camera_angle="side",

    # Kiri: hip(23) → knee(25) → ankle(27)
    parent_idx=23,
    joint_idx=25,
    child_idx=27,

    # Kanan: hip(24) → knee(26) → ankle(28)
    right_parent_idx=24,
    right_joint_idx=26,
    right_child_idx=28,

    # PROVISIONAL: menyalin squat standard.
    up_threshold=160.0,
    down_threshold=100.0,
    hysteresis=5.0,
    smooth_window=5,

    # PROVISIONAL: selaras good_rom_deg, bukan standar ROM ideal/klinis.
    rom_reference=100.0,

    feedback_rules=FeedbackRules(
        deep_rom_deg=70.0,
        good_rom_deg=95.0,
        low_rom="Kedalaman jump squat kurang. Turunkan pinggul lebih dalam sebelum melompat.",
        good_rom="Kedalaman jump squat sudah sangat baik.",
        low_consistency=(
            "Gerakan jump squat kurang konsisten. "
            "Jaga tempo lompatan."
        ),
        low_stability=(
            "Tubuh terlalu banyak bergoyang. "
            "Fokuskan berat badan di tengah kaki."
        ),
    ),

    calibration_status="provisional",
    calibration_note=(
        "PROVISIONAL: threshold menyalin squat standard; lompatan tidak "
        "diukur (rep = sudut lutut). Wajib kalibrasi video berlabel "
        "side-view sebelum threshold dipakai final."
    ),
)
