FLAT_GREY = (0.2, 0.2, 0.2)


def set_flat_background(world) -> None:
    # Blender 5.x ignores use_nodes=False on worlds and always renders the node
    # tree, so the flat grey must be set on the Background node itself.
    world.color = FLAT_GREY
    nodes = world.node_tree.nodes
    background = next((n for n in nodes if n.type == "BACKGROUND"), None)
    if background is None:
        background = nodes.new("ShaderNodeBackground")
        output = next(n for n in nodes if n.type == "OUTPUT_WORLD")
        world.node_tree.links.new(background.outputs["Background"], output.inputs["Surface"])
    background.inputs["Color"].default_value = (*FLAT_GREY, 1.0)
    background.inputs["Strength"].default_value = 1.0
