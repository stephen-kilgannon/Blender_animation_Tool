def set_render_settings(scene, engine, resolution_x, resolution_y,
                        frame_start, frame_end, output_path, file_format="PNG"):
    """
    Configure scene render settings for headless or interactive rendering.

    engine: "CYCLES" for path tracing (cinematic output),
            "BLENDER_EEVEE_NEXT" for rasterization (fast previs).
    Returns scene.
    """
    scene.render.engine = engine
    scene.render.resolution_x = resolution_x
    scene.render.resolution_y = resolution_y
    scene.frame_start = frame_start
    scene.frame_end = frame_end
    scene.render.filepath = output_path
    scene.render.image_settings.file_format = file_format
    return scene


def build_render_command(blender_exe, blend_file, frame_start, frame_end, output_path):
    """
    Build a headless Blender render command as a list for subprocess.run.

    Returns the argument list — caller is responsible for executing it.
    Always renders the full frame_start..frame_end range as an animation sequence.
    """
    return [
        blender_exe,
        "--background",
        blend_file,
        "--render-output", output_path,
        "--render-format", "PNG",  # format fixed to PNG; caller uses set_render_settings for EXR
        "--frame-start", str(frame_start),
        "--frame-end", str(frame_end),
        "--render-anim",
    ]
