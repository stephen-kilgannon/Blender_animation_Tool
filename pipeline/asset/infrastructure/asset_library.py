import bpy

_CRAWL_DATA_TYPES = ("objects", "materials", "node_groups", "actions")


def mark_asset(obj, catalog="", description="", author="", tags=()):
    obj.asset_mark()
    obj.asset_data.catalog_id = catalog
    obj.asset_data.description = description
    obj.asset_data.author = author
    for tag in tags:
        obj.asset_data.tags.new(tag)
    return obj.asset_data


def clear_asset(obj):
    obj.asset_clear()


def get_library_paths():
    libs = bpy.context.preferences.filepaths.asset_libraries
    return [{"name": lib.name, "path": lib.path} for lib in libs]


def list_assets_in_file(filepath):
    assets = []
    with bpy.data.libraries.load(filepath, assets_only=True) as (data_from, _):
        for data_type in _CRAWL_DATA_TYPES:
            for name in getattr(data_from, data_type, []):
                assets.append((data_type, name))
    return assets
