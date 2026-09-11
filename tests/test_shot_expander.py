import pytest
from pipeline.scene.application.shot_expander import expand_shots


_LAYOUTS = {
    "office_row": {
        "slots": [
            {"id": "left",    "location": [-2.5, 0.0, 0.0]},
            {"id": "center",  "location": [0.0,  0.0, 0.0]},
        ]
    },
    "solo_spotlight": {
        "slots": [{"id": "subject", "location": [0.0, 0.0, 0.0]}]
    },
}

_RENDER_PROFILES = {
    "storyboard": {
        "resolution": [512, 512],
        "camera": {"type": "ORTHO", "ortho_scale": 8.0, "location": [0.0, -10.0, 3.5], "rotation_euler": [1.5707963, 0.0, 0.0]},
        "world":  {"background_color": [1.0, 1.0, 1.0, 1.0], "strength": 3.0},
    },
    "dramatic": {
        "resolution": [1920, 1080],
        "camera": {"type": "ORTHO", "ortho_scale": 8.0, "location": [0.0, -10.0, 3.5], "rotation_euler": [1.5707963, 0.0, 0.0]},
        "world":  {"background_color": [0.05, 0.05, 0.1, 1.0], "strength": 1.5},
    },
}

_CLIPS = {
    "sasha_idle":  {"character": "sasha",  "preset": "breathing", "amplitude_scale": 1.0, "duration_frames": 48},
    "trevor_idle": {"character": "trevor", "preset": "breathing", "amplitude_scale": 1.3, "duration_frames": 48},
    "neil_idle":   {"character": "neil",   "preset": "breathing", "amplitude_scale": 0.9, "duration_frames": 48},
}

_EXPLICIT_SHOT = {
    "office_scene_01": {
        "duration_frames": 120,
        "fps": 24,
        "layout": "office_row",
        "render_profile": "storyboard",
        "cast": [
            {"slot": "left",   "character": "neil",  "clip": "neil_idle"},
            {"slot": "center", "character": "sasha", "clip": "sasha_idle"},
        ],
    }
}

_VARY_SHOT = {
    "crew_solo": {
        "duration_frames": 72,
        "fps": 24,
        "layout": "solo_spotlight",
        "vary": {
            "render_profile": ["storyboard", "dramatic"],
            "cast": [
                [{"slot": "subject", "character": "sasha",  "clip": "sasha_idle"}],
                [{"slot": "subject", "character": "trevor", "clip": "trevor_idle"}],
                [{"slot": "subject", "character": "neil",   "clip": "neil_idle"}],
            ],
        },
    }
}


def test_expand_explicit_shot_produces_one_result():
    result = expand_shots(_EXPLICIT_SHOT, _LAYOUTS, _RENDER_PROFILES, _CLIPS)
    assert len(result) == 1


def test_expand_explicit_shot_name_is_key():
    result = expand_shots(_EXPLICIT_SHOT, _LAYOUTS, _RENDER_PROFILES, _CLIPS)
    assert result[0]["name"] == "office_scene_01"


def test_expand_explicit_shot_resolves_slot_position():
    result = expand_shots(_EXPLICIT_SHOT, _LAYOUTS, _RENDER_PROFILES, _CLIPS)
    chars = {c["name"]: c for c in result[0]["characters"]}
    assert chars["neil"]["location"] == [-2.5, 0.0, 0.0]
    assert chars["sasha"]["location"] == [0.0, 0.0, 0.0]


def test_expand_explicit_shot_inlines_render_profile():
    result = expand_shots(_EXPLICIT_SHOT, _LAYOUTS, _RENDER_PROFILES, _CLIPS)
    assert result[0]["render_profile"] == _RENDER_PROFILES["storyboard"]


def test_expand_explicit_shot_resolves_character_from_clip():
    result = expand_shots(_EXPLICIT_SHOT, _LAYOUTS, _RENDER_PROFILES, _CLIPS)
    sasha = next(c for c in result[0]["characters"] if c["name"] == "sasha")
    assert sasha["character"] == "sasha"
    assert sasha["action_name"] == "sasha_idle"
    assert sasha["duration_frames"] == 48


def test_expand_vary_shot_produces_cartesian_product():
    result = expand_shots(_VARY_SHOT, _LAYOUTS, _RENDER_PROFILES, _CLIPS)
    assert len(result) == 6  # 2 render_profiles × 3 cast options


def test_expand_vary_shot_name_uses_correct_pattern():
    result = expand_shots(_VARY_SHOT, _LAYOUTS, _RENDER_PROFILES, _CLIPS)
    names = [r["name"] for r in result]
    assert "crew_solo__rp-storyboard__cast-0" in names
    assert "crew_solo__rp-dramatic__cast-2" in names


def test_expand_unknown_layout_raises_key_error():
    shots = {"s": {"duration_frames": 72, "fps": 24, "layout": "no_such_layout",
                   "render_profile": "storyboard",
                   "cast": [{"slot": "subject", "character": "sasha", "clip": "sasha_idle"}]}}
    with pytest.raises(KeyError, match="no_such_layout"):
        expand_shots(shots, _LAYOUTS, _RENDER_PROFILES, _CLIPS)


def test_expand_unknown_render_profile_raises_key_error():
    shots = {"s": {"duration_frames": 72, "fps": 24, "layout": "solo_spotlight",
                   "render_profile": "no_such_profile",
                   "cast": [{"slot": "subject", "character": "sasha", "clip": "sasha_idle"}]}}
    with pytest.raises(KeyError, match="no_such_profile"):
        expand_shots(shots, _LAYOUTS, _RENDER_PROFILES, _CLIPS)
