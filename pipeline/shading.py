import bpy


def create_pbr_shader(obj, roughness_seed, color_seed):
    """
    Build a procedural PBR material and assign it to obj.

    Creates a Noise Texture (roughness variation) and Voronoi Texture (color variation),
    both wired into a Principled BSDF. Seeds are offset by obj.name's character sum so
    identical seed values produce unique results across different objects in the scene.
    Returns the new material.
    """
    name_offset = sum(ord(c) for c in obj.name)

    mat = bpy.data.materials.new(name=f"{obj.name}_pbr")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    links = mat.node_tree.links

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    noise = nodes.new("ShaderNodeTexNoise")
    voronoi = nodes.new("ShaderNodeTexVoronoi")
    output = nodes.new("ShaderNodeOutputMaterial")

    noise.inputs["Scale"].default_value = (name_offset + roughness_seed) % 20 + 1
    voronoi.inputs["Scale"].default_value = (name_offset + color_seed) % 20 + 1

    links.new(noise.outputs["Fac"], bsdf.inputs["Roughness"])
    links.new(voronoi.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    obj.data.materials.append(mat)
    return mat
