import bpy

_CRAWL_DATA_TYPES = ("objects", "materials", "node_groups", "actions")


def mark_asset(obj, catalog="", description="", author="", tags=()):
    """
    Mark obj as a Blender asset and assign catalog metadata.

    obj must support asset_mark() — typically an Object, Material, or NodeTree.
    catalog: slash-separated path string matching the Asset Browser tree (e.g. "weapons/rifles").
    Returns the asset metadata object.
    """
    obj.asset_mark()
    obj.asset_data.catalog_id = catalog
    obj.asset_data.description = description
    obj.asset_data.author = author
    for tag in tags:
        obj.asset_data.tags.new(tag)
    return obj.asset_data


def clear_asset(obj):
    """Remove asset status from obj. After this call obj.asset_data is None."""
    obj.asset_clear()


def get_library_paths():
    """
    Return registered asset library dicts, each with 'name' and 'path' keys.

    Reads from Blender user preferences. Returns [] if no libraries are registered.
    """
    libs = bpy.context.preferences.filepaths.asset_libraries
    return [{"name": lib.name, "path": lib.path} for lib in libs]


def list_assets_in_file(filepath):
    """
    Crawl a blend-file for assets without loading full geometry.

    Uses assets_only=True so Blender reads only asset metadata headers, not mesh
    data — safe to call on large production files without memory overhead.
    Returns a list of (data_type, name) tuples across objects, materials,
    node_groups, and actions.
    """
    assets = []
    with bpy.data.libraries.load(filepath, assets_only=True) as (data_from, _):
        for data_type in _CRAWL_DATA_TYPES:
            for name in getattr(data_from, data_type, []):
                assets.append((data_type, name))
    return assets
