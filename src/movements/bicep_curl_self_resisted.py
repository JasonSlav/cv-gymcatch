"""
Konfigurasi gerakan BICEP CURL SELF-RESISTED (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut siku (shoulder → elbow → wrist). Kamera: depan.

Status EXACT MATCH hanya pada sisi kanan (4/4 rep, smooth 3/5/7); sisi kiri
hanya 1 rep valid. Threshold tervalidasi via sudut siku, bukan resistance
band; kiri perlu pengumpulan data tambahan.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

BICEP_CURL_SELF_RESISTED_CONFIG = MovementConfig(
    name="bicep_curl_self_resisted",
    joint_name="elbow",
    camera_angle="front",

    # Kiri: shoulder(11) → elbow(13) → wrist(15)
    parent_idx=11,
    joint_idx=13,
    child_idx=15,

    # Kanan: shoulder(12) → elbow(14) → wrist(16)
    right_parent_idx=12,
    right_joint_idx=14,
    right_child_idx=16,

    # Hasil kalibrasi Fase A (grid search h5/s5)
    up_threshold=125.0,
    down_threshold=115.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=46.54,

    feedback_rules=FeedbackRules(
        deep_rom_deg=30.0,
        good_rom_deg=40.0,
        low_rom="Amplitudo curl kurang. Tekuk siku lebih dalam.",
        good_rom="Amplitudo curl sudah sangat baik.",
        low_consistency=(
            "Gerakan curl kurang konsisten. "
            "Jaga tempo tekul-embangkan tetap terkontrol."
        ),
        low_stability=(
            "Torso terlalu banyak bergoyang. "
            "Jaga siku tetap menempel badan."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase A: R4 exact di smooth 3/5/7; kiri hanya 1 rep valid. "
        "Tervalidasi via sudut siku 2D, bukan resistance band."
    ),
)
