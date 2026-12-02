"""
Konfigurasi gerakan REVERSE LUNGE (langkah mundur).

Sudut yang dianalisis: sudut lutut (hip → knee → ankle). Kamera: samping.
Sudut lutut kaki yang sama diukur seperti lunge maju.

Threshold EXACT MATCH Fase B2 (n=1): R1/1 stabil di smooth 3/5/7, margin
19.68° (paling besar di set ini).
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

REVERSE_LUNGE_CONFIG = MovementConfig(
    name="reverse_lunge",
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

    # Hasil kalibrasi Fase B2 (grid search h5/s5): berdiri ~155°, bawah ~90°.
    up_threshold=155.0,
    down_threshold=90.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 hasil kalibrasi.
    rom_reference=104.42,

    feedback_rules=FeedbackRules(
        deep_rom_deg=60.0,
        good_rom_deg=104.0,
        low_rom="Kedalaman reverse lunge kurang. Turunkan lutut belakang lebih dalam.",
        good_rom="Kedalaman reverse lunge sudah sangat baik.",
        low_consistency=(
            "Gerakan reverse lunge kurang konsisten. "
            "Jaga tempo & jarak langkah."
        ),
        low_stability=(
            "Tubuh bergoyang. "
            "Fokus pada satu titik & tegakkan torso."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B2 (n=1): R1/1 exact di smooth 3/5/7; ROM ~104°, gap 65°, "
        "margin 19.68°. Hysteresis 5° & smoothing 5 dipertahankan."
    ),
)
