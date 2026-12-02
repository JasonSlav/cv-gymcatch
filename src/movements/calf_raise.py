"""
Konfigurasi gerakan CALF RAISE (standing calf raise).

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
ROM kecil (~30°) — preseden superman (ROM ~17°) terbukti exact_match dengan
hysteresis 5° dan smoothing 5.

Threshold EXACT MATCH Fase B (n=1): R2/2 stabil di smooth 3/5/7, margin
10.27°. ROM kecil (~31°) dengan gap threshold 5°.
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

    # Hasil kalibrasi Fase B (grid search h5/s5): datar ~105°, jinjit ~110°.
    up_threshold=110.0,
    down_threshold=105.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 hasil kalibrasi.
    rom_reference=31.13,

    feedback_rules=FeedbackRules(
        deep_rom_deg=18.0,
        good_rom_deg=31.0,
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
        "Fase B (n=1): R2/2 exact di smooth 3/5/7; ROM ~31°, gap 5°, "
        "margin 10.27°. Foot index rawan noise — h5/s5 wajib dipertahankan."
    ),
)
