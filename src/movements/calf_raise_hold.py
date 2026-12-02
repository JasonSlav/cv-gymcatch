"""
Konfigurasi gerakan CALF RAISE HOLD (isometrik/tahan di puncak jinjit).

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
Gerakan statis: skor memakai durasi tahan + stabilitas (pola vsit_hold);
rentang gerak memang minimal saat posisi ditahan.

Threshold PROVISIONAL: hold terukur 26.7 dtk vs target 30 dtk (n=1);
video lebih pendek dari target — label C-provisional.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

CALF_RAISE_HOLD_CONFIG = MovementConfig(
    name="calf_raise_hold",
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

    # Ambang state machine (tahan posisi): 95°-115°, puncak jinjit.
    # Nilai deskriptif — gerakan statis dinilai dari durasi + stabilitas.
    up_threshold=115.0,
    down_threshold=95.0,

    # Hold statis: ROM kecil karena posisi ditahan.
    rom_reference=25.0,
    exercise_type="static",
    target_duration_sec=30.0,

    feedback_rules=FeedbackRules(
        deep_rom_deg=15.0,
        good_rom_deg=25.0,
        low_rom="Posisi tahan calf raise sudah tinggi, pertahankan!",
        good_rom="Posisi tahan calf raise sudah sangat baik.",
        low_consistency="Posisi tahan sudah stabil. Pertahankan!",
        low_stability=(
            "Tubuh bergoyang. Jaga torso tegak & tumit tetap tinggi."
        ),
    ),

    calibration_status="provisional",
    calibration_note=(
        "Fase B (n=1): hold terukur 26.7 dtk (sisi L) vs target 30 dtk — "
        "video lebih pendek dari target, skor durasi masih C-provisional. "
        "Band 95-115° deskriptif (statis dinilai durasi + stabilitas)."
    ),
)
