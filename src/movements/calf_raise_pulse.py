"""
Konfigurasi gerakan CALF RAISE PULSE (beat kecil di puncak jinjit).

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
Pulse = repetisi amplitudo kecil di zona atas angkat (~10°); gerakan cepat.

Threshold PROVISIONAL pra-kalibrasi: estimasi zona puncak dari hasil
kalibrasi calf_raise (up 110°). WAJIB video pulse murni di puncak — video
calf-raise-single-leg (angkat penuh cepat) TIDAK mewakili gerakan ini.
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

    # PROVISIONAL pra-kalibrasi: pulse di zona puncak (108°-118°).
    up_threshold=118.0,
    down_threshold=108.0,
    hysteresis=5.0,
    smooth_window=3,

    # PROVISIONAL: pulse ROM kecil (~10°), bukan standar ROM ideal/klinis.
    rom_reference=10.0,

    feedback_rules=FeedbackRules(
        deep_rom_deg=5.0,
        good_rom_deg=10.0,
        low_rom="Ketinggian pulse kurang. Jaga beat tetap di puncak jinjit.",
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
        "PROVISIONAL pra-kalibrasi: threshold estimasi zona puncak dari "
        "calf_raise (110/105) dipangkas; belum ada video pulse murni. "
        "ROM kecil (~10°) & cepat — wajib kalibrasi video berlabel "
        "side-view (5-10 beat di puncak) sebelum dipakai final."
    ),
)
