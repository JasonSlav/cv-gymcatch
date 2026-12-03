"""
Konfigurasi gerakan CALF RAISE SINGLE LEG (dynamic, satu kaki).

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
Video kalibrasi: "dynamic single-leg calf raise standing" (heel raise, satu
kaki, dekat dinding). Sisi yang terhitung = ankle kaki penumpu (ROM penuh).

Threshold EXACT MATCH Fase B2 n=2: band 120/100 tetap; smoothing naik ke
s5 (video-2 R4 exact di s3/s5/s7; video-1 s3-only 11 rep).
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

    # Hasil kalibrasi Fase B2 n=2: band 120/100 dipertahankan; smoothing
    # naik dari 3 ke 5 — video-2 exact R4 di smooth 3/5/7.
    up_threshold=120.0,
    down_threshold=100.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 video-2.
    rom_reference=34.17,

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

    calibration_status="exact_match",
    calibration_note=(
        "Fase B2 n=2: video-2 ('dynamic single-leg calf raise standing', "
        "tempo lambat) exact R4 di smooth 3/5/7 — smoothing config naik "
        "dari s3 ke s5. Video-1 (tempo cepat, 11 rep) hanya stabil di s3; "
        "band 120/100 tetap untuk keduanya. Foot index rawan noise."
    ),
)
