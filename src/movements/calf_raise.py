"""
Konfigurasi gerakan CALF RAISE (standing calf raise).

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
ROM kecil (~30°) — preseden superman (ROM ~17°) terbukti exact_match dengan
hysteresis 5° dan smoothing 5.

Threshold EXACT MATCH Fase B2 n=2: video-2 L5/R5 exact di smooth 3/5/7
(120/115, margin 7.12°); video-1 R2 exact di band lama 110/105.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

CALF_RAISE_CONFIG = MovementConfig(
    name="calf_raise",
    joint_name="ankle",
    camera_angle="side",

    # Kiri: knee(25) → ankle(27) → foot index(31)
    parent_idx=25,
    joint_idx=27,
    child_idx=31,

    # Kanan: knee(26) → ankle(28) → foot index(32)
    right_parent_idx=26,
    right_joint_idx=28,
    right_child_idx=32,

    # Hasil kalibrasi Fase B2 video-2 (grid search h5/s5): dasar ~115°,
    # puncak ~120°.
    up_threshold=120.0,
    down_threshold=115.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 video-2.
    rom_reference=26.56,

    feedback_rules=FeedbackRules(
        deep_rom_deg=15.0,
        good_rom_deg=27.0,
        low_rom="Ketinggian calf raise kurang. Naikkan tumit setinggi mungkin.",
        good_rom="Ketinggian calf raise sudah sangat baik.",
        low_consistency=(
            "Gerakan calf raise kurang konsisten. "
            "Jaga tempo naik-turun tumit."
        ),
        low_stability=(
            "Tubuh bergoyang. "
            "Pegang penyangga & jaga torso tegak."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B2 n=2: video-2 exact L5/R5 di smooth 3/5/7 (120/115, margin "
        "7.12°); video-1 exact R2 di band lama 110/105 — band baru "
        "menghitung video-1 R2/3 (distribusi bergeser ~7°). Dipilih band "
        "video-2 (rep lebih banyak, dua sisi valid). Foot index rawan noise."
    ),
)
