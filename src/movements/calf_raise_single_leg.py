"""
Konfigurasi gerakan CALF RAISE SINGLE LEG (dynamic, satu kaki).

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
Video kalibrasi: "dynamic single-leg calf raise standing" (heel raise, satu
kaki, dekat dinding). Sisi yang terhitung = ankle kaki penumpu (ROM penuh).

Threshold PROVISIONAL Fase B (n=1): 11/11 rep stabil HANYA di smooth 3
(h5/s3); margin ~1.0° — rapuh, s5=2 dan s7=0. Tempo video cepat (~1,07 dtk/rep).
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

CALF_RAISE_SINGLE_LEG_CONFIG = MovementConfig(
    name="calf_raise_single_leg",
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
        low_rom=(
            "Ketinggian single-leg calf raise kurang. "
            "Naikkan tumit lebih tinggi."
        ),
        good_rom="Ketinggian single-leg calf raise sudah sangat baik.",
        low_consistency=(
            "Gerakan single-leg calf raise kurang konsisten. "
            "Jaga tempo naik-turun tumit."
        ),
        low_stability=(
            "Tubuh bergoyang. "
            "Pegang penyangga & jaga torso tegak."
        ),
    ),

    calibration_status="provisional",
    calibration_note=(
        "Fase B (n=1, video 'dynamic single-leg calf raise standing'): "
        "L11/11 valid, margin ~1.0°, stabil HANYA di smooth 3 (s5=2, s7=0) "
        "— pola arm_circle; s3 wajib dipertahankan. Tempo cepat "
        "(~1,07 dtk/rep); foot index rawan noise."
    ),
)
