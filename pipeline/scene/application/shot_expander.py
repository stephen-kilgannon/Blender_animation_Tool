def _resolve_slot_location(layout, slot_id):
    for slot in layout["slots"]:
        if slot["id"] == slot_id:
            return slot["location"]
    raise KeyError(f"Unknown slot: {slot_id!r}")


def _resolve_cast(cast_entries, layout, clips):
    characters = []
    for entry in cast_entries:
        clip_name = entry["clip"]
        if clip_name not in clips:
            raise KeyError(f"Unknown clip: {clip_name!r}")
        clip = clips[clip_name]
        location = _resolve_slot_location(layout, entry["slot"])
        characters.append({
            "name": entry["character"],
            "clip": clip_name,
            "action_name": clip_name,
            "character": clip["character"],
            "duration_frames": clip["duration_frames"],
            "location": location,
            "start_frame": entry.get("start_frame", 1),
        })
    return characters


def _concrete(name, template, layout, render_profile, cast_entries, clips):
    return {
        "name": name,
        "duration_frames": template["duration_frames"],
        "fps": template.get("fps", 24),
        "render_profile": render_profile,
        "characters": _resolve_cast(cast_entries, layout, clips),
    }


def expand_shots(shots, layouts, render_profiles, clips):
    result = []
    for shot_name, shot_cfg in shots.items():
        layout_name = shot_cfg["layout"]
        if layout_name not in layouts:
            raise KeyError(f"Unknown layout: {layout_name!r}")
        layout = layouts[layout_name]

        if "vary" in shot_cfg:
            vary = shot_cfg["vary"]
            for rp_name in vary["render_profile"]:
                if rp_name not in render_profiles:
                    raise KeyError(f"Unknown render_profile: {rp_name!r}")
                rp = render_profiles[rp_name]
                for cast_index, cast_entries in enumerate(vary["cast"]):
                    name = f"{shot_name}__rp-{rp_name}__cast-{cast_index}"
                    result.append(_concrete(name, shot_cfg, layout, rp, cast_entries, clips))
        else:
            rp_name = shot_cfg["render_profile"]
            if rp_name not in render_profiles:
                raise KeyError(f"Unknown render_profile: {rp_name!r}")
            rp = render_profiles[rp_name]
            result.append(_concrete(shot_name, shot_cfg, layout, rp, shot_cfg["cast"], clips))

    return result
