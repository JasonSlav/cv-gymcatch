"""
Konfigurasi gerakan SEATED (BENT-KNEE) CALF RAISE.

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
Lutut ditekuk ~90° (duduk, beban di paha); penekanan bergeser ke soleus —
satu-satunya variasi betis di daftar referensi selain standing/single-leg.

Threshold EXACT MATCH Fase B2 (n=1): L3/3 stabil di smooth 3/5/7, margin
18.36°. ROM ~49° (lebih besar dari standing calf raise).
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

SEATED_CALF_RAISE_CONFIG = MovementConfig(
    name="seated_calf_raise",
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

    # Hasil kalibrasi Fase B2 (grid search h5/s5): dasar ~115°, puncak ~125°.
    up_threshold=125.0,
    down_threshold=115.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 hasil kalibrasi.
    rom_reference=48.9,

    feedback_rules=FeedbackRules(
        deep_rom_deg=30.0,
        good_rom_deg=49.0,
        low_rom="Ketinggian seated calf raise kurang. Naikkan tumit setinggi mungkin.",
        good_rom="Ketinggian seated calf raise sudah sangat baik.",
        low_consistency=(
            "Gerakan seated calf raise kurang konsisten. "
            "Jaga tempo naik-turun tumit."
        ),
        low_stability=(
            "Tubuh bergoyang. "
            "Pegang penyangga & jaga torso tegak."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B2 (n=1): L3/3 exact di smooth 3/5/7; ROM ~49°, gap 10°, "
        "margin 18.36°. Hysteresis 5° & smoothing 5 dipertahankan."
    ),
)
