"""
Registry gerakan. Titik masuk tunggal: get_movement_config(name).

Menambah gerakan baru:
1. Salin template.py (atau squat_standard.py) → mis. lunge.py
2. Isi indeks landmark, threshold, camera_angle, dan pesan feedback
3. Daftarkan di _MOVEMENTS di bawah — selesai. Pipeline/metrics/geometry
   tidak perlu disentuh.
"""

from __future__ import annotations

from src.movements.arm_circle import ARM_CIRCLE_CONFIG
from src.movements.back_up import BACK_UP_CONFIG
from src.movements.base import (
    FeedbackRules,
    MovementConfig,
    MovementControlRules,
)
from src.movements.bicep_curl_self_resisted import BICEP_CURL_SELF_RESISTED_CONFIG
from src.movements.bird_dog import BIRD_DOG_CONFIG
from src.movements.calf_raise import CALF_RAISE_CONFIG
from src.movements.calf_raise_hold import CALF_RAISE_HOLD_CONFIG
from src.movements.calf_raise_pulse import CALF_RAISE_PULSE_CONFIG
from src.movements.calf_raise_single_leg import CALF_RAISE_SINGLE_LEG_CONFIG
from src.movements.crunch_bicycle import CRUNCH_BICYCLE_CONFIG
from src.movements.crunch_standard import CRUNCH_STANDARD_CONFIG
from src.movements.crunch_swimming import CRUNCH_SWIMMING_CONFIG
from src.movements.donkey_kick import DONKEY_KICK_CONFIG
from src.movements.glute_bridge import GLUTE_BRIDGE_CONFIG
from src.movements.jump_squat import JUMP_SQUAT_CONFIG
from src.movements.leg_raise import LEG_RAISE_CONFIG
from src.movements.lunge import LUNGE_CONFIG
from src.movements.plank_downward_dog import PLANK_DOWNWARD_DOG_CONFIG
from src.movements.plank_up_down import PLANK_UP_DOWN_CONFIG
from src.movements.prone_ytw import PRONE_YTW_CONFIG
from src.movements.pushup_close_grip import PUSHUP_CLOSE_GRIP_CONFIG
from src.movements.pushup_decline import PUSHUP_DECLINE_CONFIG
from src.movements.pushup_diamond import PUSHUP_DIAMOND_CONFIG
from src.movements.pushup_incline import PUSHUP_INCLINE_CONFIG
from src.movements.pushup_pike import PUSHUP_PIKE_CONFIG
from src.movements.pushup_standard import PUSHUP_STANDARD_CONFIG
from src.movements.pushup_triceps import PUSHUP_TRICEPS_CONFIG
from src.movements.pushup_wide import PUSHUP_WIDE_CONFIG
from src.movements.reverse_lunge import REVERSE_LUNGE_CONFIG
from src.movements.reverse_snow_angel import REVERSE_SNOW_ANGEL_CONFIG
from src.movements.seated_calf_raise import SEATED_CALF_RAISE_CONFIG
from src.movements.shoulder_taps import SHOULDER_TAPS_CONFIG
from src.movements.single_leg_glute_bridge import SINGLE_LEG_GLUTE_BRIDGE_CONFIG
from src.movements.squat_plie import SQUAT_PLIE_CONFIG
from src.movements.squat_standard import SQUAT_STANDARD_CONFIG
from src.movements.squat_sumo import SQUAT_SUMO_CONFIG
from src.movements.superman import SUPERMAN_CONFIG
from src.movements.vsit_hold import VSIT_HOLD_CONFIG
from src.movements.wall_sit import WALL_SIT_CONFIG
from src.movements.wall_walk_hold import WALL_WALK_HOLD_CONFIG

_MOVEMENTS = {
    # --- Config lama (legacy, pra-kalibrasi Fase A) ---
    "squat_standard": SQUAT_STANDARD_CONFIG,
    "squat_sumo": SQUAT_SUMO_CONFIG,
    "squat_plie": SQUAT_PLIE_CONFIG,
    "pushup_standard": PUSHUP_STANDARD_CONFIG,
    "pushup_wide": PUSHUP_WIDE_CONFIG,
    "pushup_diamond": PUSHUP_DIAMOND_CONFIG,
    "pushup_pike": PUSHUP_PIKE_CONFIG,
    "crunch_standard": CRUNCH_STANDARD_CONFIG,
    "crunch_swimming": CRUNCH_SWIMMING_CONFIG,
    "crunch_bicycle": CRUNCH_BICYCLE_CONFIG,
    "back_up": BACK_UP_CONFIG,
    "vsit_hold": VSIT_HOLD_CONFIG,

    # --- Config baru hasil kalibrasi Fase A (side/front view berlabel) ---
    "arm_circle": ARM_CIRCLE_CONFIG,
    "bird_dog": BIRD_DOG_CONFIG,
    "pushup_close_grip": PUSHUP_CLOSE_GRIP_CONFIG,
    "pushup_decline": PUSHUP_DECLINE_CONFIG,
    "plank_downward_dog": PLANK_DOWNWARD_DOG_CONFIG,
    "pushup_incline": PUSHUP_INCLINE_CONFIG,
    "shoulder_taps": SHOULDER_TAPS_CONFIG,
    "plank_up_down": PLANK_UP_DOWN_CONFIG,
    "prone_ytw": PRONE_YTW_CONFIG,
    "reverse_snow_angel": REVERSE_SNOW_ANGEL_CONFIG,
    "bicep_curl_self_resisted": BICEP_CURL_SELF_RESISTED_CONFIG,
    "superman": SUPERMAN_CONFIG,
    "pushup_triceps": PUSHUP_TRICEPS_CONFIG,
    "wall_walk_hold": WALL_WALK_HOLD_CONFIG,

    # --- Config baru bagian bawah tubuh (PROVISIONAL pra-kalibrasi) ---
    "glute_bridge": GLUTE_BRIDGE_CONFIG,
    "donkey_kick": DONKEY_KICK_CONFIG,
    "lunge": LUNGE_CONFIG,
    "wall_sit": WALL_SIT_CONFIG,
    "calf_raise": CALF_RAISE_CONFIG,
    "calf_raise_single_leg": CALF_RAISE_SINGLE_LEG_CONFIG,
    "calf_raise_hold": CALF_RAISE_HOLD_CONFIG,

    # --- Config kelengkapan 5 per grup (PROVISIONAL pra-kalibrasi) ---
    "leg_raise": LEG_RAISE_CONFIG,
    "single_leg_glute_bridge": SINGLE_LEG_GLUTE_BRIDGE_CONFIG,
    "reverse_lunge": REVERSE_LUNGE_CONFIG,
    "jump_squat": JUMP_SQUAT_CONFIG,
    "seated_calf_raise": SEATED_CALF_RAISE_CONFIG,
    "calf_raise_pulse": CALF_RAISE_PULSE_CONFIG,
}


def get_movement_config(name: str) -> MovementConfig:
    """
    Ambil konfigurasi gerakan berdasarkan nama (case-insensitive).

    Raises
    ------
    ValueError
        Jika nama gerakan tidak terdaftar.
    """
    key = (name or "").strip().lower()
    if key not in _MOVEMENTS:
        raise ValueError(
            f"Gerakan tidak dikenal: {name!r}. Tersedia: {sorted(_MOVEMENTS)}"
        )
    return _MOVEMENTS[key]


__all__ = [
    "FeedbackRules",
    "MovementConfig",
    "MovementControlRules",
    "get_movement_config",
    "SQUAT_STANDARD_CONFIG",
    "SQUAT_SUMO_CONFIG",
    "SQUAT_PLIE_CONFIG",
    "PUSHUP_STANDARD_CONFIG",
    "PUSHUP_WIDE_CONFIG",
    "PUSHUP_DIAMOND_CONFIG",
    "PUSHUP_PIKE_CONFIG",
    "CRUNCH_STANDARD_CONFIG",
    "CRUNCH_SWIMMING_CONFIG",
    "CRUNCH_BICYCLE_CONFIG",
    "BACK_UP_CONFIG",
    "VSIT_HOLD_CONFIG",
    "ARM_CIRCLE_CONFIG",
    "BIRD_DOG_CONFIG",
    "PUSHUP_CLOSE_GRIP_CONFIG",
    "PUSHUP_DECLINE_CONFIG",
    "PLANK_DOWNWARD_DOG_CONFIG",
    "PUSHUP_INCLINE_CONFIG",
    "SHOULDER_TAPS_CONFIG",
    "PLANK_UP_DOWN_CONFIG",
    "PRONE_YTW_CONFIG",
    "REVERSE_SNOW_ANGEL_CONFIG",
    "BICEP_CURL_SELF_RESISTED_CONFIG",
    "SUPERMAN_CONFIG",
    "PUSHUP_TRICEPS_CONFIG",
    "WALL_WALK_HOLD_CONFIG",
    "GLUTE_BRIDGE_CONFIG",
    "DONKEY_KICK_CONFIG",
    "LUNGE_CONFIG",
    "WALL_SIT_CONFIG",
    "CALF_RAISE_CONFIG",
    "CALF_RAISE_SINGLE_LEG_CONFIG",
    "CALF_RAISE_HOLD_CONFIG",
    "LEG_RAISE_CONFIG",
    "SINGLE_LEG_GLUTE_BRIDGE_CONFIG",
    "REVERSE_LUNGE_CONFIG",
    "JUMP_SQUAT_CONFIG",
    "SEATED_CALF_RAISE_CONFIG",
    "CALF_RAISE_PULSE_CONFIG",
]
