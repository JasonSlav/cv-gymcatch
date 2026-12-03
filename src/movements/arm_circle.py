"""
Konfigurasi gerakan ARM CIRCLE (hasil kalibrasi Fase A).

Sudut yang dianalisis: sudut bahu (hip → shoulder → elbow). Kamera: depan.

Status PROVISIONAL: video 2.6 detik (3 rep, sisi kanan); 3 rep hanya stabil
di smooth 3 (smooth 7 = 0) dan threshold rendah (up=65/down=60). Belum siap
produksi; terdaftar untuk riset.
Fase B2 n=2: video-3 (5.1s, front, download) konfirmasi band sama — L2/R2
match di smooth 5 (65/60), margin lebar 61.8°. Band tetap dipertahankan.
"""

from __future__ import annotations

from src.movements.base import FeedbackRules, MovementConfig

ARM_CIRCLE_CONFIG = MovementConfig(
    name="arm_circle",
    joint_name="shoulder",
    camera_angle="front",

    # Kiri: hip(23) → shoulder(11) → elbow(13)
    parent_idx=23,
    joint_idx=11,
    child_idx=13,

    # Kanan: hip(24) → shoulder(12) → elbow(14)
    right_parent_idx=24,
    right_joint_idx=12,
    right_child_idx=14,

    # Hasil kalibrasi Fase A (grid search h5/s5)
    up_threshold=65.0,
    down_threshold=60.0,
    hysteresis=5.0,
    smooth_window=5,

    rom_reference=70.84,

    feedback_rules=FeedbackRules(
        deep_rom_deg=45.0,
        good_rom_deg=65.0,
        low_rom="Lingkaran lengan terlalu kecil. Perbesar radius gerakan.",
        good_rom="Lingkaran lengan sudah sangat baik.",
        low_consistency="Gerakan arm circle kurang konsisten. Jaga tempo putaran.",
        low_stability=(
            "Torso terlalu banyak bergoyang. "
            "Kencangkan core saat memutar lengan."
        ),
    ),

    metric_kind="revolutions",

    calibration_status="provisional",
    calibration_note=(
        "Fase A: exact 3 rep hanya di smooth 3 (smooth 7 = 0); video 2.6 dtk; "
        "threshold rendah (up=65/down=60). PROVISIONAL, bukan produksi. "
        "Fase B2 n=2: video-3 konfirmasi band sama — L2/R2 exact di smooth "
        "3/5/7 (65/60, margin 61.8°); video masih pendek (5.1s, ~2 putaran)."
    ),
)
