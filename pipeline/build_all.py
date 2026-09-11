import os
import subprocess
import sys

BLENDER = os.environ.get("BLENDER_BIN", "blender")

_B = [BLENDER, "--factory-startup", "--background"]

STEPS = [
    ("Humanoid template",
     [*_B, "--python", "pipeline/gen_humanoid_template.py",
      "--", "library/humanoid_template.blend"]),
    ("Assemble characters",
     [*_B, "--python", "pipeline/assemble_characters.py",
      "--", "registry/characters.json", "library", "characters"]),
    ("Render all",
     [*_B, "--python", "pipeline/render_batch.py",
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
