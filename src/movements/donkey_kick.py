"""
Konfigurasi gerakan DONKEY KICK (abduksi-ekstensi pinggul posisi quadruped).

Sudut yang dianalisis: sudut pinggul (shoulder → hip → knee). Kamera: samping.
Sudut hip naik saat paha terangkat ke belakang-atas; proksi kerja glute,
bukan pengukuran EMG.

Threshold EXACT MATCH Fase B (n=1): R2/2 stabil di smooth 3/5/7, margin
5.07°. ROM besar (~122°) karena sudut diukur dari bahu→pinggul→lutut.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

DONKEY_KICK_CONFIG = MovementConfig(
    name="donkey_kick",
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

    # Hasil kalibrasi Fase B (grid search h5/s5): netral ~90°, puncak ~165°.
    up_threshold=165.0,
    down_threshold=90.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 hasil kalibrasi.
    rom_reference=122.27,

    feedback_rules=FeedbackRules(
        deep_rom_deg=70.0,
        good_rom_deg=122.0,
        low_rom=(
            "Ketinggian donkey kick kurang. "
            "Angkat kaki lebih tinggi ke arah langit-langit."
        ),
        good_rom="Ketinggian donkey kick sudah sangat baik.",
        low_consistency=(
            "Gerakan donkey kick kurang konsisten. "
            "Jaga tempo angkat-turun kaki."
        ),
        low_stability=(
            "Torso terlalu banyak bergoyang. "
            "Jaga punggung tetap datar."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B (n=1): R2/2 exact di smooth 3/5/7; ROM ~122° (kaki dekat "
        "kamera); margin kecil 5.07° — h5/s5 wajib dipertahankan. Kaki sisi "
        "depan tidak bergerak di video (0 rep kiri valid)."
    ),
)
