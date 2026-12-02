"""
Konfigurasi gerakan JUMP SQUAT.

Sudut yang dianalisis: sudut lutut (hip → knee → ankle). Kamera: samping.
Yang terukur = repetisi dari sudut lutut (pola squat); lompatan vertikalnya
sendiri TIDAK diukur (butuh trajektori) — rep dihitung saat squat + mendarat.

Threshold EXACT MATCH Fase B2 (n=1): L9/R9 stabil di smooth 3/5/7, margin
19.2°. Band sempit (143-153°) karena rep cepat; FAST_MOVEMENTS wajib.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

JUMP_SQUAT_CONFIG = MovementConfig(
    name="jump_squat",
    joint_name="knee",
    camera_angle="side",

    # Kiri: hip(23) → knee(25) → ankle(27)
    parent_idx=23,
    joint_idx=25,
    child_idx=27,

    # Kanan: hip(24) → knee(26) → ankle(28)
    right_parent_idx=24,
    right_joint_idx=26,
    right_child_idx=28,

    # Hasil kalibrasi Fase B2 (grid halus h5/s5, gerakan cepat): band
    # squat-mendarat 143°-153°.
    up_threshold=153.0,
    down_threshold=143.0,
    hysteresis=5.0,
    smooth_window=5,

    # Selaras rom_p75 hasil kalibrasi.
    rom_reference=82.95,

    feedback_rules=FeedbackRules(
        deep_rom_deg=50.0,
        good_rom_deg=83.0,
        low_rom="Kedalaman jump squat kurang. Turunkan pinggul lebih dalam sebelum melompat.",
        good_rom="Kedalaman jump squat sudah sangat baik.",
        low_consistency=(
            "Gerakan jump squat kurang konsisten. "
            "Jaga tempo lompatan."
        ),
        low_stability=(
            "Tubuh terlalu banyak bergoyang. "
            "Fokuskan berat badan di tengah kaki."
        ),
    ),

    calibration_status="exact_match",
    calibration_note=(
        "Fase B2 (n=1): L9/R9 exact di smooth 3/5/7; ROM ~83°, gap 10°, "
        "margin 19.2°; gerakan cepat -> FAST_MOVEMENTS (min durasi 0.3 dtk). "
        "Lompatan tetap tidak diukur — rep = sudut lutut."
    ),
)
