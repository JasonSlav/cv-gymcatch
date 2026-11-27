"""
Konfigurasi gerakan PUSH-UP CLOSE GRIP (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut siku (shoulder → elbow → wrist). Kamera: samping.

Status UNSTABLE: 3/3 rep hanya tervalidasi di sisi kiri; margin threshold
perlu diverifikasi dari kurva. Belum siap produksi; terdaftar untuk riset.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

PUSHUP_CLOSE_GRIP_CONFIG = MovementConfig(
    name="pushup_close_grip",
    joint_name="elbow",
    camera_angle="side",

    # Kiri: shoulder(11) → elbow(13) → wrist(15)
    parent_idx=11,
    joint_idx=13,
    child_idx=15,

    # Kanan: shoulder(12) → elbow(14) → wrist(16)
    right_parent_idx=12,
    right_joint_idx=14,
    right_child_idx=16,

    # Hasil kalibrasi Fase A (grid search h5/s5)
    up_threshold=150.0,
    down_threshold=75.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=97.34,

    feedback_rules=FeedbackRules(
        deep_rom_deg=65.0,
        good_rom_deg=90.0,
        low_rom="Kedalaman push-up close grip kurang. Turunkan dada lebih dalam.",
        good_rom="Kedalaman push-up close grip sudah sangat baik.",
        low_consistency=(
            "Gerakan push-up close grip kurang konsisten. "
            "Jaga tempo turun-naik."
        ),
        low_stability=(
            "Pinggul terlalu banyak bergoyang. "
            "Kencangkan core dan jaga siku dekat badan."
        ),
    ),

    calibration_status="unstable",
    calibration_note=(
        "Fase A: L3/R? (s3=L3 s5=L3 s7=L2); margin threshold perlu diverifikasi "
        "dari kurva. UNSTABLE, bukan produksi."
    ),
)
