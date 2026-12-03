"""
Konfigurasi gerakan CALF RAISE ON STEP (jinjit di tepi step/undakan).

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
Berdiri di tepi step: tumit bisa turun di bawah bibir step -> ROM lebih besar
dari standing calf raise. Otot target sama (betis).

Threshold EXACT MATCH Fase B2 n=2: band 130/100 (h5/s5) valid di kedua
video — video-1 L4/4, video-2 L6/R6, margin 5.74°. ROM ~60°.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

CALF_RAISE_STEP_CONFIG = MovementConfig(
    name="calf_raise_step",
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

    # Hasil kalibrasi Fase B2 n=2: band 130/100 dipertahankan — video-1
    # L4/4 dan video-2 L6/R6 exact di smooth 3/5/7.
    up_threshold=130.0,
    down_threshold=100.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 video-2.
    rom_reference=60.97,

    feedback_rules=FeedbackRules(
        deep_rom_deg=40.0,
        good_rom_deg=61.0,
        low_rom=(
            "Ketinggian calf raise step kurang. "
            "Turunkan tumit di bawah bibir step & naikkan jinjit setinggi mungkin."
        ),
        good_rom="Ketinggian calf raise step sudah sangat baik.",
        low_consistency=(
            "Gerakan calf raise step kurang konsisten. "
            "Jaga tempo naik-turun tumit."
        ),
        low_stability=(
            "Tubuh bergoyang. "
            "Pegang penyangga & jaga torso tegak."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B2 n=2: video-1 L4/4 dan video-2 L6/R6 exact di band sama "
        "(130/100, h5/s5) — naik kelas dari unstable (n=1). ROM ~60° "
        "(tumit turun di bawah bibir step). Margin video-2 5.74°."
    ),
)
