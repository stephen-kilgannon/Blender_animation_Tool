from pipeline.render.domain.types import RenderProfile, RenderJob


def test_render_profile():
    profile = RenderProfile(name="turnaround", resolution=(1920, 1080), engine="BLENDER_EEVEE")
    assert profile.resolution == (1920, 1080)


def test_render_profile_stores_name():
    profile = RenderProfile(name="silhouette", resolution=(512, 512), engine="BLENDER_EEVEE")
    assert profile.name == "silhouette"


def test_render_profile_stores_engine():
    profile = RenderProfile(name="turnaround", resolution=(1920, 1080), engine="CYCLES")
    assert profile.engine == "CYCLES"


def test_render_job():
    job = RenderJob(character="sasha", profile="turnaround", output_dir="renders/sasha")
    assert job.character == "sasha"


def test_render_job_stores_profile():
    job = RenderJob(character="neil", profile="silhouette", output_dir="renders/neil")
    assert job.profile == "silhouette"


def test_render_job_stores_output_dir():
    job = RenderJob(character="sasha", profile="turnaround", output_dir="renders/sasha")
    assert job.output_dir == "renders/sasha"
