"""
Konfigurasi gerakan REVERSE LUNGE (langkah mundur).

Sudut yang dianalisis: sudut lutut (hip → knee → ankle). Kamera: samping.
Sudut lutut kaki yang sama diukur seperti lunge maju.

Threshold PROVISIONAL: menyalin lunge (exact_match Fase B, 150/90). Wajib
kalibrasi video berlabel sebelum dipakai final.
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

    # PROVISIONAL: menyalin lunge (exact_match Fase B).
    up_threshold=150.0,
    down_threshold=90.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 lunge (video reverse lunge belum ada).
    rom_reference=104.2,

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

    calibration_status="provisional",
    calibration_note=(
        "PROVISIONAL: threshold menyalin lunge (exact_match Fase B; bukan "
        "hasil grid search video sendiri). Wajib kalibrasi video berlabel "
        "side-view sebelum threshold dipakai final."
    ),
)
