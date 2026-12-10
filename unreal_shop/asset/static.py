import unreal

from .core import get_assets, resolve_asset


def get_static_mesh(
    asset: str | unreal.StaticMesh,
) -> unreal.StaticMesh:
    """Resolve a static mesh asset."""
    return resolve_asset(asset, unreal.StaticMesh)


def get_static_meshes(
    directory: str = "/Game",
    *,
    recursive: bool = True,
) -> list[unreal.StaticMesh]:
    """Return static meshes within a content directory."""
    return get_assets(
        directory,
        recursive=recursive,
        asset_type=unreal.StaticMesh,
    )