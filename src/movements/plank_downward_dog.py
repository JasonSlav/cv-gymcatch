"""
Konfigurasi gerakan PLANK DOWNWARD DOG (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut pinggul (shoulder → hip → knee). Kamera: samping.

Status EXACT MATCH (kalibrasi side-view, 1 video, B-provisional): 3/3 rep
kanan exact di smooth 3/5/7. Threshold side-view tidak dipindahkan ke
config front tanpa video kalibrasi front.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

PLANK_DOWNWARD_DOG_CONFIG = MovementConfig(
    name="plank_downward_dog",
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
    up_threshold=155.0,
    down_threshold=105.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=83.53,

    feedback_rules=FeedbackRules(
        deep_rom_deg=55.0,
        good_rom_deg=75.0,
        low_rom="Transisi plank → downward dog kurang dalam.",
        good_rom="Transisi plank → downward dog sudah sangat baik.",
        low_consistency=(
            "Transisi kurang konsisten. "
            "Jaga tempo naik-pinggul dan kembali ke plank."
        ),
        low_stability=(
            "Posisi terlalu banyak bergoyang. "
            "Jaga lengan dan punggung tetap lurus."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase A: R3 exact di smooth 3/5/7 (B-provisional, 1 video side-view)."
    ),
)
