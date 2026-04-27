import os
import subprocess
import sys

BLENDER = os.environ.get("BLENDER_BIN", "blender")

STEPS = [
    ("Humanoid template",
     [BLENDER, "--background", "--python", "pipeline/gen_humanoid_template.py",
      "--", "library/humanoid_template.blend"]),
    ("Bot template",
     [BLENDER, "--background", "--python", "pipeline/gen_bot_template.py",
      "--", "library/bot_template.blend"]),
    ("Shared library",
     [BLENDER, "--background", "--python", "pipeline/gen_library.py",
      "--", "library/devsecops_library.blend"]),
    ("Hair library",
     [BLENDER, "--background", "--python", "pipeline/gen_hair_library.py",
      "--", "library/hair_library.blend"]),
    ("Props library",
     [BLENDER, "--background", "--python", "pipeline/gen_props_library.py",
      "--", "library/props_library.blend"]),
    ("Assemble characters",
     [BLENDER, "--background", "--python", "pipeline/assemble_characters.py",
      "--", "characters/characters_registry.json", "library", "characters"]),
    ("Render all",
     [BLENDER, "--background", "--python", "pipeline/render_batch.py",
      "--", "--all"]),
    ("Validate colors",
     [BLENDER, "--background", "--python", "pipeline/validate_blend_colors.py",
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
