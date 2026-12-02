"""
Konfigurasi gerakan WALL SIT (isometrik/tahan posisi di dinding).

Sudut yang dianalisis: sudut lutut (hip → knee → ankle). Kamera: samping.
Gerakan statis: skor memakai durasi tahan + stabilitas (pola vsit_hold);
rentang gerak memang minimal saat posisi ditahan.

Threshold PROVISIONAL pra-kalibrasi: band tahan sekitar 90° (rentang 70-120°).
Wajib kalibrasi video berlabel sebelum dipakai final.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

WALL_SIT_CONFIG = MovementConfig(
    name="wall_sit",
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

    # Ambang state machine (tahan posisi): 70°-120°, sekitar 90° ideal.
    up_threshold=120.0,
    down_threshold=70.0,

    # Wall sit statis: ROM kecil karena posisi ditahan.
    rom_reference=40.0,
    exercise_type="static",
    target_duration_sec=30.0,

    feedback_rules=FeedbackRules(
        deep_rom_deg=40.0,
        good_rom_deg=45.0,
        low_rom="Posisi tahan wall sit sudah dalam, pertahankan!",
        good_rom="Posisi tahan wall sit sudah sangat baik.",
        low_consistency="Posisi tahan sudah stabil. Pertahankan!",
        low_stability=(
            "Tubuh bergoyang. Jaga punggung tetap menempel dinding."
        ),
    ),

    calibration_status="provisional",
    calibration_note=(
        "PROVISIONAL: band 70-120° masih estimasi geometri. Video kalibrasi "
        "fase 2 (wallsit-1/2) GAGAL target durasi — hold terukur 4.0 & 8.7 "
        "dtk vs target 30 dtk (wallsit-2 juga terlalu tegak, lutut 105-112° "
        "vs ideal ~90°); status butuh_rekaman_ulang. Wajib rekaman >= 30 dtk."
    ),
)
