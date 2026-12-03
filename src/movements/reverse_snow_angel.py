"""
Konfigurasi gerakan REVERSE SNOW ANGEL (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut bahu (hip → shoulder → elbow). Kamera: depan.

Status UNSTABLE: validitas frame video-1 rendah (0.46), margin tipis.
Fase B2 n=2: video-3 konfirmasi band sama (R4/4); L masih undercount
karena tracking intermiten. Belum siap produksi; terdaftar untuk riset.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

REVERSE_SNOW_ANGEL_CONFIG = MovementConfig(
    name="reverse_snow_angel",
    joint_name="shoulder",
    camera_angle="front",

    # Kiri: hip(23) → shoulder(11) → elbow(13)
    parent_idx=23,
    joint_idx=11,
    child_idx=13,

    # Kanan: hip(24) → shoulder(12) → elbow(14)
    right_parent_idx=24,
    right_joint_idx=12,
    right_child_idx=14,

    # Hasil kalibrasi Fase A (grid search h5/s5)
    up_threshold=135.0,
    down_threshold=125.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=42.66,

    feedback_rules=FeedbackRules(
        deep_rom_deg=25.0,
        good_rom_deg=35.0,
        low_rom="Amplitudo gerakan kurang. Rentangkan lengan lebih jauh.",
        good_rom="Amplitudo reverse snow angel sudah sangat baik.",
        low_consistency=(
            "Gerakan kurang konsisten. "
            "Jaga lengan tetap dekat lantai sepanjang lintasan."
        ),
        low_stability=(
            "Torso terlalu banyak bergoyang. "
            "Jaga posisi tubuh tetap stabil."
        ),
    ),

    calibration_status="unstable",
    calibration_note=(
        "Fase A: L4/R? (s3=L4 s5=L4 s7=L3); valid_ratio 0.46, margin tipis. "
        "UNSTABLE, bukan produksi. "
        "Fase B2 n=2: video-3 (front, download) konfirmasi band sama — "
        "R4/4 match (konsistensi 0.90), L1 (tracking intermiten); band "
        "135/125 tetap dipertahankan."
    ),
)
