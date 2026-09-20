import os
import subprocess
import sys

BLENDER = os.environ.get("BLENDER_BIN", "blender")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

_B = [
    BLENDER, "--factory-startup", "--background",
    "--python-expr", f"import sys; sys.path.insert(0, r'{ROOT}')",
]

STEPS = [
    ("Props library",
     [*_B, "--python", "pipeline/asset/infrastructure/gen_props_library.py",
      "--", "library/props_library.blend"]),
    ("Humanoid template",
     [*_B, "--python", "pipeline/character/infrastructure/gen_humanoid_template.py",
      "--", "library/humanoid_template.blend"]),
    ("Bot template",
     [*_B, "--python", "pipeline/character/infrastructure/gen_bot_template.py",
      "--", "library/bot_template.blend"]),
    ("Heavy mech template",
     [*_B, "--python", "pipeline/character/infrastructure/gen_heavy_mech_template.py",
      "--", "library/heavy_mech_template.blend"]),
    ("Hair library",
     [*_B, "--python", "pipeline/asset/infrastructure/gen_hair_library.py",
      "--", "library/hair_library.blend"]),
    ("Assemble characters",
     [*_B, "--python", "pipeline/character/infrastructure/assemble_characters.py",
      "--", "registry/characters", "library", "characters"]),
    ("Render all",
     [*_B, "--python", "pipeline/render/infrastructure/render_batch.py",
      "--", "--all"]),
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
