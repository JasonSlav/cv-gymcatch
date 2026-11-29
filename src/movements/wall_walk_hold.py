"""
Konfigurasi gerakan WALL WALK HOLD (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut bahu (hip → shoulder → elbow). Kamera: samping.

Status EXACT MATCH (1/1 rep kanan, smooth 3/5/7, B-provisional). Video
kalibrasi adalah repetisi wall-walk, bukan static hold; kalibrasi memakai
STATIC mode + override up=115/down=25 untuk stabilitas smoothing, tetapi
exercise_type tetap "dynamic" agar dihitung sebagai repetisi.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

WALL_WALK_HOLD_CONFIG = MovementConfig(
    name="wall_walk_hold",
    joint_name="shoulder",
    camera_angle="side",

    # Kiri: hip(23) → shoulder(11) → elbow(13)
    parent_idx=23,
    joint_idx=11,
    child_idx=13,

    # Kanan: hip(24) → shoulder(12) → elbow(14)
    right_parent_idx=24,
    right_joint_idx=12,
    right_child_idx=14,

    # Hasil kalibrasi Fase A (grid search h5/s5)
    up_threshold=115.0,
    down_threshold=25.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=118.65,

    feedback_rules=FeedbackRules(
        deep_rom_deg=70.0,
        good_rom_deg=100.0,
        low_rom="Jangkauan wall walk kurang. Dekatkan kaki ke dinding lebih jauh.",
        good_rom="Jangkauan wall walk sudah sangat baik.",
        low_consistency=(
            "Gerakan wall walk kurang konsisten. "
            "Jaga tempo langkah tangan tetap terkontrol."
        ),
        low_stability=(
            "Torso terlalu banyak bergoyang. "
            "Kencangkan core saat berjalan di dinding."
        ),
    ),

    metric_kind="hold",

    calibration_status="exact_match",
    calibration_note=(
        "Fase A: R1 exact di smooth 3/5/7 (B-provisional). Video = repetisi "
        "wall-walk; kalibrasi memakai STATIC mode + override up=115/down=25; "
        "exercise_type tetap dynamic."
    ),
)
