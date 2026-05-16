import argparse
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy


def list_scene_files(scenes_dir: str) -> list[str]:
    if not os.path.isdir(scenes_dir):
        return []
    return sorted(
        os.path.join(scenes_dir, f)
        for f in os.listdir(scenes_dir)
        if f.endswith(".blend")
    )


def shot_name_from_path(path: str) -> str:
    return os.path.splitext(os.path.basename(path))[0]


def frame_output_path(output_dir: str, shot_name: str) -> str:
    return os.path.join(output_dir, shot_name, "frame_####.png")


def render_scene(shot_name: str, blend_path: str, output_dir: str) -> None:
    pass  # implemented in Task 2


def main() -> None:
    pass  # implemented in Task 2


if __name__ == "__main__":
    main()
