"""
Konfigurasi gerakan SEATED (BENT-KNEE) CALF RAISE.

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
Lutut ditekuk ~90° (duduk, beban di paha); penekanan bergeser ke soleus —
satu-satunya variasi betis di daftar referensi selain standing/single-leg.

Threshold PROVISIONAL: menyalin calf raise (exact_match Fase B, 110/105).
Wajib kalibrasi video berlabel (kursi harus masuk frame) sebelum final.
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

    # PROVISIONAL: menyalin calf raise (exact_match Fase B).
    up_threshold=110.0,
    down_threshold=105.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 calf raise (video seated belum ada).
    rom_reference=31.13,

    feedback_rules=FeedbackRules(
        deep_rom_deg=18.0,
        good_rom_deg=31.0,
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

    calibration_status="provisional",
    calibration_note=(
        "PROVISIONAL: threshold menyalin calf raise (exact_match Fase B; "
        "bukan hasil grid search video sendiri). Video harus menampilkan "
        "kursi + telapak kaki jelas; wajib kalibrasi sebelum final."
    ),
)
