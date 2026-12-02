"""
Konfigurasi gerakan LUNGE (langkah maju/mundur, beban tubuh).

Sudut yang dianalisis: sudut lutut (hip → knee → ankle). Kamera: samping.
Sudut lutut kaki depan yang dipakai, sama seperti keluarga squat.

Threshold EXACT MATCH Fase B (n=1): L3/R3 stabil di smooth 3/5/7, margin
16.4° (paling besar di set Fase B).
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

LUNGE_CONFIG = MovementConfig(
    name="lunge",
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

    # Hasil kalibrasi Fase B (grid search h5/s5): berdiri ~150°, bawah ~90°.
    up_threshold=150.0,
    down_threshold=90.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 hasil kalibrasi.
    rom_reference=104.2,

    feedback_rules=FeedbackRules(
        deep_rom_deg=60.0,
        good_rom_deg=104.0,
        low_rom="Kedalaman lunge kurang. Turunkan lutut belakang lebih dalam.",
        good_rom="Kedalaman lunge sudah sangat baik.",
        low_consistency=(
            "Gerakan lunge kurang konsisten. "
            "Jaga tempo & jarak langkah."
        ),
        low_stability=(
            "Tubuh bergoyang. "
            "Fokus pada satu titik & tegakkan torso."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B (n=1): L3/R3 exact di smooth 3/5/7; ROM ~104°, gap 60°, "
        "margin 16.4° — paling robust di set ini."
    ),
)
