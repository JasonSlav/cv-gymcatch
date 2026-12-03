"""
Konfigurasi gerakan PUSH-UP DECLINE (hasil kalibrasi Fase A + B2).

Sudut yang dianalisis: sudut siku (shoulder → elbow → wrist). Kamera: samping.

Status EXACT MATCH Fase B2 (n=2): video-3 R3/3 exact di smooth 3/5/7
(135/90, margin 11.68°, konsistensi 0.97); video-1 L5 unstable di Fase A.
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

    # Hasil kalibrasi Fase B2 video-3 (grid search h5/s5): turun ~90°,
    # naik ~135°.
    up_threshold=135.0,
    down_threshold=90.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 video-3.
    rom_reference=79.32,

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

    calibration_status="exact_match",
    calibration_note=(
        "Fase B2 n=2: video-3 R3/3 exact di smooth 3/5/7 (135/90, margin "
        "11.68°, konsistensi 0.97); video-1 L5 unstable di band lama "
        "145/100 (Fase A). Sisi kiri video-3 gagal track (download)."
    ),
)
