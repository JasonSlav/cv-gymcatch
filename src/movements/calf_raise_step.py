"""
Konfigurasi gerakan CALF RAISE ON STEP (jinjit di tepi step/undakan).

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
Berdiri di tepi step: tumit bisa turun di bawah bibir step -> ROM lebih besar
dari standing calf raise. Otot target sama (betis).

Threshold UNSTABLE Fase B2 (n=1): L4/4 valid di smooth 5 & 7, margin 5.68°
(s3 memberi 6 — pola pushup_decline). ROM ~65°, lebih besar dari standing.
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

    # Hasil kalibrasi Fase B2 (grid search h5/s5): dasar ~100°, puncak ~130°.
    # Stabil di smooth 5 & 7 (4 rep); smooth 3 memberi 6 — status unstable.
    up_threshold=130.0,
    down_threshold=100.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 hasil kalibrasi.
    rom_reference=64.82,

    feedback_rules=FeedbackRules(
        deep_rom_deg=40.0,
        good_rom_deg=65.0,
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

    calibration_status="unstable",
    calibration_note=(
        "Fase B2 (n=1): L4/4 valid, margin 5.68°; match di smooth 5 & 7 "
        "(4 rep), smooth 3 memberi 6 — status unstable, pola pushup_decline "
        "(s3 lebih sensitif). Config memakai s5. ROM ~65°, konsistensi 0.80."
    ),
)
