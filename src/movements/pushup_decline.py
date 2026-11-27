"""
Konfigurasi gerakan PUSH-UP DECLINE (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut siku (shoulder → elbow → wrist). Kamera: samping.

Status UNSTABLE: rep ke-5 berada di tepi akhir video; terdeteksi di smooth
3/5 tetapi hilang di smooth 7. Wajib verifikasi visual; bukan produksi.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

PUSHUP_DECLINE_CONFIG = MovementConfig(
    name="pushup_decline",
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
    up_threshold=145.0,
    down_threshold=100.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=76.82,

    feedback_rules=FeedbackRules(
        deep_rom_deg=50.0,
        good_rom_deg=70.0,
        low_rom="Kedalaman decline push-up kurang. Turunkan dada lebih dalam.",
        good_rom="Kedalaman decline push-up sudah sangat baik.",
        low_consistency=(
            "Gerakan decline push-up kurang konsisten. "
            "Jaga tempo turun-naik."
        ),
        low_stability=(
            "Pinggul terlalu banyak bergoyang. "
            "Jaga torso tetap sejajar sepanjang gerakan."
        ),
    ),

    calibration_status="unstable",
    calibration_note=(
        "Fase A: L5/R? (s3=L5 s5=L5 s7=L4); rep ke-5 di tepi akhir video dan "
        "hilang di smooth 7. UNSTABLE, bukan produksi."
    ),
)
