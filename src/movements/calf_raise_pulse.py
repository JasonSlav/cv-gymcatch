"""
Konfigurasi gerakan CALF RAISE PULSE (repetisi kecil di puncak jinjit).

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
Pulse = rep amplitudo kecil di zona atas angkat; sudut hanya bergerak di
rentang puncak. Otot target sama dengan calf raise (betis).

Threshold PROVISIONAL Fase B (n=1): 11/11 rep stabil HANYA di smooth 3
(h5/s3); margin ~1.0° — rapuh, s5=2 dan s7=0. Video kalibrasi berisi angkat
penuh cepat (bukan pulse murni di puncak).
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

CALF_RAISE_PULSE_CONFIG = MovementConfig(
    name="calf_raise_pulse",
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

    # Hasil kalibrasi Fase B (grid halus, h5/s3): puncak ~120°, dasar ~100°.
    # WAJIB smooth_window=3: s5=2 rep, s7=0 rep; margin ~1.0°.
    up_threshold=120.0,
    down_threshold=100.0,
    hysteresis=5.0,
    smooth_window=3,

    # Selaras rom_p75 hasil kalibrasi (angkat cepat, ROM ~28°).
    rom_reference=27.6,

    feedback_rules=FeedbackRules(
        deep_rom_deg=15.0,
        good_rom_deg=27.0,
        low_rom="Ketinggian pulse kurang. Naikkan tumit lebih tinggi di tiap beat.",
        good_rom="Ketinggian pulse sudah sangat baik.",
        low_consistency=(
            "Gerakan pulse kurang konsisten. "
            "Jaga tempo beat tetap ritmis."
        ),
        low_stability=(
            "Tubuh bergoyang. "
            "Pegang penyangga & jaga torso tegak."
        ),
    ),

    calibration_status="provisional",
    calibration_note=(
        "Fase B (n=1): L11/11 valid, margin ~1.0°, stabil HANYA di smooth 3 "
        "(s5=2, s7=0) — pola arm_circle; s3 wajib dipertahankan. Video "
        "kalibrasi berisi angkat penuh cepat (11 rep, ~1.07 dtk/rep), bukan "
        "pulse murni di puncak; foot index rawan noise."
    ),
)
