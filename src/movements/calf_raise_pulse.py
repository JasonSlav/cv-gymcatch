"""
Konfigurasi gerakan CALF RAISE PULSE (beat kecil di puncak jinjit).

Sudut yang dianalisis: sudut ankle (knee → ankle → foot index). Kamera: samping.
Pulse = repetisi amplitudo kecil di zona atas angkat. Video kalibrasi
"Calf-Raise-Pulses" (download) berisi ~30 beat visual pada 13 detik.

Threshold hasil kalibrasi 2026-12-03: band 145/138 derajat. Detektor 2D
@15 fps dengan h5/s3 mendeteksi 15 beat (target visual 30) -> status
FALLBACK, bukan exact_match. Sinyal pulse cepat menyempit di zona atas;
underscore ini keterbatasan sampling/2D, bukan klaim akurasi.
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

    # Kalibrasi 2026-12-03: band pulse terukur 145/138 derajat.
    up_threshold=145.0,
    down_threshold=138.0,
    hysteresis=5.0,
    smooth_window=3,

    # Pulse ROM kecil (~24° pada smoothing 3), bukan ROM klinis penuh.
    rom_reference=24.17,

    feedback_rules=FeedbackRules(
        deep_rom_deg=10.0,
        good_rom_deg=20.0,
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
        "Kalibrasi 2026-12-03 (n=1): target visual 30 beat, detektor 2D "
        "@15 fps h5/s3 mendeteksi 15 beat (fallback, bukan exact_match). "
        "Band 145/138°, sisi kanan tidak tervalidasi. Bukan produksi; "
        "butuh metrik trajektori/sampling lebih tinggi untuk pulse cepat."
    ),
)
