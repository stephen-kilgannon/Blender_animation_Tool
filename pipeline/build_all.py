import os
import subprocess
import sys

BLENDER = os.environ.get("BLENDER_BIN", "blender")

_B = [BLENDER, "--factory-startup", "--background"]

STEPS = [
    ("Humanoid template",
     [*_B, "--python", "pipeline/gen_humanoid_template.py",
      "--", "library/humanoid_template.blend", "6.8"]),
    ("Bot template",
     [*_B, "--python", "pipeline/gen_bot_template.py",
      "--", "library/bot_template.blend"]),
    ("Heavy mech template",
     [*_B, "--python", "pipeline/gen_heavy_mech_template.py",
      "--", "library/heavy_mech_template.blend"]),
    ("Shared library",
     [*_B, "--python", "pipeline/gen_library.py",
      "--", "library/devsecops_library.blend"]),
    ("Hair library",
     [*_B, "--python", "pipeline/gen_hair_library.py",
      "--", "library/hair_library.blend"]),
    ("Props library",
     [*_B, "--python", "pipeline/gen_props_library.py",
      "--", "library/props_library.blend"]),
    ("Costume library",
     [*_B, "--python", "pipeline/gen_costume_library.py",
      "--", "library/costume_library.blend"]),
    ("Assemble characters",
     [*_B, "--python", "pipeline/assemble_characters.py",
      "--", "characters/characters_registry.json", "library", "characters"]),
    ("Animation clips",
     [*_B, "--python", "pipeline/gen_animation_clips.py",
      "--", "animations_registry.json", "library/animations_library.blend"]),
    ("Assemble scenes",
     [*_B, "--python", "pipeline/scene_builder.py",
      "--", "shots_registry.json", "layouts_registry.json", "render_profiles.json",
      "animations_registry.json", "characters", "library/animations_library.blend", "scenes"]),
    ("Inspect scenes",
     [*_B, "--python", "pipeline/inspect_scenes.py",
      "--", "scenes"]),
    ("Validate animation",
     [*_B, "--python", "pipeline/validate_animation.py",
      "--", "scenes/office_scene_01.blend"]),
    ("Render all",
     [*_B, "--python", "pipeline/render_batch.py",
      "--", "--all"]),
    ("Render scenes",
     [*_B, "--python", "pipeline/render_scenes.py",
      "--", "--all"]),
    ("Validate colors",
     [*_B, "--python", "pipeline/validate_blend_colors.py",
      "--", "characters/characters_registry.json", "characters", "validation_blend"]),
]


def run_step(description: str, cmd: list) -> None:
    print(f"\n{'='*60}")
    print(f"[build_all] {description}")
    print(f"{'='*60}")
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(f"[build_all] FAILED: {description} (exit {result.returncode})")
        sys.exit(result.returncode)


def main() -> None:
    os.makedirs("library", exist_ok=True)
    for description, cmd in STEPS:
        run_step(description, cmd)
    print("\n[build_all] All steps complete.")


if __name__ == "__main__":
    main()
