def set_render_settings(scene, engine, resolution_x, resolution_y,
                        frame_start, frame_end, output_path, file_format="PNG"):
    scene.render.engine = engine
    scene.render.resolution_x = resolution_x
    scene.render.resolution_y = resolution_y
    scene.frame_start = frame_start
    scene.frame_end = frame_end
    scene.render.filepath = output_path
    scene.render.image_settings.file_format = file_format
    return scene


def build_render_command(blender_exe, blend_file, frame_start, frame_end, output_path):
    return [
        blender_exe,
        "--background",
        blend_file,
        "--render-output", output_path,
        "--render-format", "PNG",
        "--frame-start", str(frame_start),
        "--frame-end", str(frame_end),
        "--render-anim",
    ]
