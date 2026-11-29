"""
Konfigurasi gerakan PRONE YTW (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut bahu (hip → shoulder → elbow). Kamera: depan.

Status PROVISIONAL: report Fase A menandai exact_match, tetapi hanya
berdasarkan 1 repetisi (n=1) — tidak cukup untuk klaim robustness.
Override status menjadi provisional; terdaftar untuk riset.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

PRONE_YTW_CONFIG = MovementConfig(
    name="prone_ytw",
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
    up_threshold=160.0,
    down_threshold=75.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=152.92,

    feedback_rules=FeedbackRules(
        deep_rom_deg=100.0,
        good_rom_deg=140.0,
        low_rom="Amplitudo YTW kurang. Angkat lengan lebih tinggi.",
        good_rom="Amplitudo YTW sudah sangat baik.",
        low_consistency=(
            "Gerakan YTW kurang konsisten. "
            "Jaga tempo angkat-turun lengan."
        ),
        low_stability=(
            "Torso terlalu banyak bergoyang. "
            "Jaga dada tetap menempel lantai."
        ),
    ),

    metric_kind="sequence",

    calibration_status="provisional",
    calibration_note=(
        "Fase A report exact_match tetapi n=1 (L1). Override menjadi "
        "provisional; jangan klaim robustness."
    ),
)
