"""
Konfigurasi gerakan SUPERMAN (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut pinggul (shoulder → hip → knee). Kamera: samping.

Status EXACT MATCH (5/5 kedua sisi di smooth 3/5/7), tetapi ROM sangat kecil
(~17.9°) dengan gap threshold 5° dan margin 1.76° — hysteresis 10° merusak
hitungan kanan, jadi h5/s5 wajib dipertahankan.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

SUPERMAN_CONFIG = MovementConfig(
    name="superman",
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

    # Hasil kalibrasi Fase A (grid search h5/s5)
    up_threshold=173.0,
    down_threshold=168.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=17.87,

    feedback_rules=FeedbackRules(
        deep_rom_deg=10.0,
        good_rom_deg=15.0,
        low_rom="Angkat dada & kaki lebih tinggi saat superman.",
        good_rom="Amplitudo superman sudah sangat baik.",
        low_consistency=(
            "Gerakan superman kurang konsisten. "
            "Jaga tempo angkat-turun tetap terkontrol."
        ),
        low_stability=(
            "Pinggul terlalu banyak bergoyang. "
            "Jaga posisi pinggul tetap stabil."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase A: L5/R5 exact di smooth 3/5/7; ROM ~17.9°, gap 5°, margin "
        "1.76°. Hysteresis 10° merusak kanan (L4/R0) — h5/s5 wajib."
    ),
)
