"""
Headless Blender integration smoke test.
Run from project root with:
    "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe" \
        --background --python tests/blender_smoke_test.py
"""
import sys
import bpy


def main():
    version = bpy.app.version
    version_str = ".".join(str(v) for v in version)
    print(f"[SMOKE] Blender version: {version_str}")

    if version[0] < 5:
        print(f"[SMOKE] FAIL: expected Blender 5.x, got {version_str}")
        sys.exit(1)

    # Blender 5.0 uses the extensions system; extensions installed under
    # user_default are importable as bl_ext.user_default.<name>.
    # Fall back to the bare module name for dev/legacy setups.
    scifi_pipeline = None
    for mod_name in ("bl_ext.user_default.scifi_pipeline", "scifi_pipeline"):
        try:
            import importlib
            scifi_pipeline = importlib.import_module(mod_name)
            print("[SMOKE] PASS: scifi_pipeline is importable")
            break
        except ImportError:
            continue

    if scifi_pipeline is None:
        print("[SMOKE] FAIL: cannot import scifi_pipeline")
        print("[SMOKE] Ensure the symlink exists and the extension is enabled in preferences.")
        sys.exit(1)

    try:
        scifi_pipeline.register()
        print("[SMOKE] PASS: register() completed without error")
        scifi_pipeline.unregister()
        print("[SMOKE] PASS: unregister() completed without error")
    except Exception as exc:
        print(f"[SMOKE] FAIL: register/unregister raised: {exc}")
        sys.exit(1)

    print("[SMOKE] All checks passed.")


main()
