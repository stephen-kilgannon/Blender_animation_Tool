from pipeline.animation.domain.types import AnimationClip


def test_animation_clip():
    clip = AnimationClip(name="idle", frame_start=1, frame_end=60)
    assert clip.name == "idle"
    assert clip.frame_end == 60


def test_animation_clip_frame_start():
    clip = AnimationClip(name="walk", frame_start=0, frame_end=24)
    assert clip.frame_start == 0
    assert clip.frame_end == 24
