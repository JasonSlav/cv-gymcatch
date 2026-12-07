"""Katalog tampilan gerakan untuk UI home, history, dan detail."""

from __future__ import annotations

MOVEMENT_LABELS = {
    "squat_standard": "Squat Biasa",
    "squat_sumo": "Squat Sumo",
    "squat_plie": "Squat Plie",
    "pushup_standard": "Push-up Normal",
    "pushup_wide": "Push-up Lebar",
    "pushup_diamond": "Push-up Diamond",
    "pushup_pike": "Push-up Pike",
    "crunch_standard": "Crunch Biasa",
    "crunch_swimming": "Crunch Swimming",
    "crunch_bicycle": "Crunch Bicycle",
    "back_up": "Back Up",
    "vsit_hold": "V-Sit Hold",
    "arm_circle": "Lingkaran Lengan",
    "bird_dog": "Bird Dog",
    "pushup_close_grip": "Push-up Close Grip",
    "pushup_decline": "Push-up Decline",
    "plank_downward_dog": "Plank Downward Dog",
    "pushup_incline": "Push-up Incline",
    "shoulder_taps": "Shoulder Taps",
    "plank_up_down": "Plank Up-Down",
    "prone_ytw": "Prone Y-T-W",
    "reverse_snow_angel": "Reverse Snow Angel",
    "bicep_curl_self_resisted": "Bicep Curl Self-Resisted",
    "superman": "Superman",
    "pushup_triceps": "Push-up Triceps",
    "wall_walk_hold": "Wall Walk Hold",
    "glute_bridge": "Glute Bridge",
    "donkey_kick": "Donkey Kick",
    "lunge": "Lunge",
    "calf_raise": "Calf Raise",
    "calf_raise_single_leg": "Calf Raise Satu Kaki",
    "calf_raise_pulse": "Calf Raise Pulse",
    "leg_raise": "Leg Raise",
    "single_leg_glute_bridge": "Glute Bridge Satu Kaki",
    "reverse_lunge": "Reverse Lunge",
    "jump_squat": "Jump Squat",
    "seated_calf_raise": "Seated Calf Raise",
    "calf_raise_step": "Calf Raise Step",
}

MOVEMENT_LABELS_EN = {
    "squat_standard": "Standard Squat",
    "squat_sumo": "Sumo Squat",
    "squat_plie": "Plie Squat",
    "pushup_standard": "Standard Push-up",
    "pushup_wide": "Wide Push-up",
    "pushup_diamond": "Diamond Push-up",
    "pushup_pike": "Pike Push-up",
    "crunch_standard": "Standard Crunch",
    "crunch_swimming": "Swimming Crunch",
    "crunch_bicycle": "Bicycle Crunch",
    "back_up": "Back Extension",
    "vsit_hold": "V-Sit Hold",
    "arm_circle": "Arm Circle",
    "bird_dog": "Bird Dog",
    "pushup_close_grip": "Close-Grip Push-up",
    "pushup_decline": "Decline Push-up",
    "plank_downward_dog": "Downward Dog Plank",
    "pushup_incline": "Incline Push-up",
    "shoulder_taps": "Shoulder Taps",
    "plank_up_down": "Plank Up-Down",
    "prone_ytw": "Prone Y-T-W",
    "reverse_snow_angel": "Reverse Snow Angel",
    "bicep_curl_self_resisted": "Self-Resisted Bicep Curl",
    "superman": "Superman",
    "pushup_triceps": "Triceps Push-up",
    "wall_walk_hold": "Wall Walk Hold",
    "glute_bridge": "Glute Bridge",
    "donkey_kick": "Donkey Kick",
    "lunge": "Lunge",
    "calf_raise": "Calf Raise",
    "calf_raise_single_leg": "Single-Leg Calf Raise",
    "calf_raise_pulse": "Calf Raise Pulse",
    "leg_raise": "Leg Raise",
    "single_leg_glute_bridge": "Single-Leg Glute Bridge",
    "reverse_lunge": "Reverse Lunge",
    "jump_squat": "Jump Squat",
    "seated_calf_raise": "Seated Calf Raise",
    "calf_raise_step": "Calf Raise Step",
}

MOVEMENT_GROUP_OF = {
    "pushup_standard": "chest",
    "pushup_wide": "chest",
    "pushup_diamond": ("chest", "arms"),
    "pushup_incline": "chest",
    "pushup_decline": "chest",
    "superman": "back",
    "reverse_snow_angel": "back",
    "prone_ytw": "back",
    "bird_dog": "back",
    "back_up": "back",
    "pushup_pike": "shoulders",
    "arm_circle": "shoulders",
    "shoulder_taps": "shoulders",
    "wall_walk_hold": "shoulders",
    "plank_downward_dog": "shoulders",
    "pushup_close_grip": "arms",
    "pushup_triceps": "arms",
    "bicep_curl_self_resisted": "arms",
    "plank_up_down": "arms",
    "crunch_standard": "abdominal",
    "crunch_bicycle": "abdominal",
    "crunch_swimming": "abdominal",
    "vsit_hold": "abdominal",
    "leg_raise": "abdominal",
    "squat_sumo": "hip",
    "squat_plie": "hip",
    "glute_bridge": "hip",
    "donkey_kick": "hip",
    "single_leg_glute_bridge": "hip",
    "squat_standard": "thigh",
    "lunge": "thigh",
    "reverse_lunge": "thigh",
    "jump_squat": "thigh",
    "calf_raise": "calf",
    "calf_raise_single_leg": "calf",
    "calf_raise_pulse": "calf",
    "seated_calf_raise": "calf",
    "calf_raise_step": "calf",
}

# Nama & deskripsi grup: verbatim dari referensi overhaul (Lovable).
MOVEMENT_GROUPS_UI = [
    {
        "id": "chest",
        "image": "anatomy-chest.png",
        "name": "Chest Muscles",
        "description": "Optimize your chest muscles",
    },
    {
        "id": "back",
        "image": "anatomy-back.png",
        "name": "Back Muscles",
        "description": "Optimize your back muscles",
    },
    {
        "id": "shoulders",
        "image": "anatomy-shoulders.png",
        "name": "Shoulders Muscles",
        "description": "Optimize your shoulders muscles",
    },
    {
        "id": "arms",
        "image": "anatomy-arms.png",
        "name": "Arm Muscles",
        "description": "Optimize your arm muscles",
    },
    {
        "id": "abdominal",
        "image": "anatomy-abdominal.png",
        "name": "Abdominal Muscles",
        "description": "Optimize your abdominal muscles",
    },
    {
        "id": "hip",
        "image": "anatomy-hip.png",
        "name": "Hip Muscles",
        "description": "Optimize your hips muscles",
    },
    {
        "id": "thigh",
        "image": "anatomy-thigh.png",
        "name": "Thigh Muscles",
        "description": "Optimize your thigh muscles",
    },
    {
        "id": "calf",
        "image": "anatomy-calf.png",
        "name": "Calf Muscles",
        "description": "Optimize your calves muscles",
    },
]

_HORIZONTAL_EXERCISE_RE = (
    "Push-up", "Push Up", "Plank", "Extension", "Superman",
    "Bridge", "Thrust", "Crunch", "Leg Raise",
)


def is_horizontal_exercise(label: str) -> bool:
    lowered = label.lower()
    return any(token.lower() in lowered for token in _HORIZONTAL_EXERCISE_RE)


def build_movement_groups_ui() -> list[dict]:
    groups = []
    for spec in MOVEMENT_GROUPS_UI:
        exercises = []
        for movement_id, group_key in MOVEMENT_GROUP_OF.items():
            # group_key bisa str (satu grup) atau tuple (tampil di banyak
            # grup, mis. diamond push-up di daftar referensi masuk chest & arms).
            if isinstance(group_key, (list, tuple, set)):
                in_group = spec["id"] in group_key
            else:
                in_group = group_key == spec["id"]
            if not in_group:
                continue
            label_id = MOVEMENT_LABELS.get(
                movement_id, movement_id.replace("_", " ").capitalize()
            )
            label_en = MOVEMENT_LABELS_EN.get(
                movement_id, movement_id.replace("_", " ").capitalize()
            )
            exercises.append(
                {
                    "slug": movement_id,
                    "name_id": label_id,
                    "name_en": label_en,
                    "horizontal": is_horizontal_exercise(label_id)
                    or is_horizontal_exercise(label_en),
                }
            )
        groups.append({**spec, "exercises": exercises})
    return groups


def movement_label(movement_type: str | None) -> str:
    """Label ramah untuk badge; fallback capitalize untuk baris DB lama."""
    key = (movement_type or "").strip().lower()
    return MOVEMENT_LABELS.get(key, key.replace("_", " ").capitalize())


__all__ = [
    "MOVEMENT_GROUP_OF",
    "MOVEMENT_GROUPS_UI",
    "MOVEMENT_LABELS",
    "MOVEMENT_LABELS_EN",
    "build_movement_groups_ui",
    "is_horizontal_exercise",
    "movement_label",
]
