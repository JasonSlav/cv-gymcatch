"""
Konfigurasi gerakan GLUTE BRIDGE (ekstensi pinggul tanpa beban).

Sudut yang dianalisis: sudut pinggul (shoulder → hip → knee). Kamera: samping.
Hip extension adalah proksi kerja gluteus maksimus, bukan pengukuran EMG.

Threshold EXACT MATCH Fase B (n=1): L3/R3 stabil di smooth 3/5/7, margin
15.45°. ROM besar (~57°) karena sudut diukur dari bahu→pinggul→lutut.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

GLUTE_BRIDGE_CONFIG = MovementConfig(
    name="glute_bridge",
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

    # Hasil kalibrasi Fase B (grid search h5/s5): bottom ~155°, puncak ~160°.
    up_threshold=160.0,
    down_threshold=155.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 hasil kalibrasi.
    rom_reference=57.19,

    feedback_rules=FeedbackRules(
        deep_rom_deg=35.0,
        good_rom_deg=57.0,
        low_rom="Ketinggian glute bridge kurang. Angkat pinggul lebih tinggi.",
        good_rom="Ketinggian glute bridge sudah sangat baik.",
        low_consistency=(
            "Gerakan glute bridge kurang konsisten. "
            "Jaga tempo naik-turun pinggul."
        ),
        low_stability=(
            "Pinggul terlalu banyak bergoyang. "
            "Jaga torso tetap stabil saat naik."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B (n=1): L3/R3 exact di smooth 3/5/7; ROM ~57°, gap 5°, "
        "margin 15.45°. Hysteresis 5° & smoothing 5 wajib dipertahankan."
    ),
)
