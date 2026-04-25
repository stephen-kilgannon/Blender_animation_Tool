import bpy


def apply_booleans(obj):
    """Apply all BOOLEAN modifiers on obj in order. Returns count applied."""
    bpy.context.view_layer.objects.active = obj
    count = 0
    for mod in list(obj.modifiers):
        if mod.type == "BOOLEAN":
            bpy.ops.object.modifier_apply(modifier=mod.name)
            count += 1
    return count


def create_proxy(obj, ratio=0.1):
    """Create a decimated low-res proxy of obj. Returns the proxy object."""
    proxy = bpy.data.objects.new(f"{obj.name}_proxy", obj.data.copy())
    bpy.context.scene.collection.objects.link(proxy)
    mod = proxy.modifiers.new(name="Decimate", type="DECIMATE")
    mod.ratio = ratio
    return proxy
