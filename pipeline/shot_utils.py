def build_shot_filename(show_prefix, shot_type, name, task, version, ext="blend"):
    """
    Format a shot filename per studio naming convention.

    Example: build_shot_filename("PRJ", "LYT", "ep01_sh010", "anim", 1)
             → "PRJ-LYT-ep01_sh010-anim-v001.blend"
    """
    return f"{show_prefix}-{shot_type}-{name}-{task}-v{version:03d}.{ext}"


def build_shot_path(sequence, shot):
    """
    Return the standard SVN repository path for a shot blend-file.

    Example: build_shot_path("ep01", "sh010")
             → "svn/pro/shots/ep01/sh010/sh010.blend"
    """
    return f"svn/pro/shots/{sequence}/{shot}/{shot}.blend"
