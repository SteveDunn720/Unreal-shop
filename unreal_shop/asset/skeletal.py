import logging

import unreal

from .core import get_assets, resolve_asset

log = logging.getLogger(__name__)


def get_skeletal_mesh(
    asset: str | unreal.SkeletalMesh,
) -> unreal.SkeletalMesh:
    """Resolve a skeletal mesh asset."""
    return resolve_asset(asset, unreal.SkeletalMesh)


def get_skeleton(
    asset: str | unreal.Object,
) -> unreal.Skeleton:
    """Resolve a skeleton from a skeleton, mesh, or animation."""
    asset = resolve_asset(asset)

    if isinstance(asset, unreal.Skeleton):
        return asset

    if isinstance(
        asset,
        (unreal.SkeletalMesh, unreal.AnimationAsset),
    ):
        skeleton = asset.get_editor_property("skeleton")

        if skeleton is None:
            raise ValueError(
                f"No skeleton assigned to {asset.get_name()}"
            )

        return skeleton

    raise TypeError(
        f"Cannot resolve skeleton from {type(asset).__name__}"
    )


def get_skeletal_meshes(
    directory: str = "/Game",
    *,
    recursive: bool = True,
) -> list[unreal.SkeletalMesh]:
    """Return skeletal meshes within a content directory."""
    return get_assets(
        directory,
        recursive=recursive,
        asset_type=unreal.SkeletalMesh,
    )


def get_skeletons(
    directory: str = "/Game",
    *,
    recursive: bool = True,
) -> list[unreal.Skeleton]:
    """Return skeletons within a content directory."""
    return get_assets(
        directory,
        recursive=recursive,
        asset_type=unreal.Skeleton,
    )


def share_skeleton(
    first_asset: str | unreal.Object,
    second_asset: str | unreal.Object,
) -> bool:
    """Return whether two assets use the same skeleton."""
    first = get_skeleton(first_asset)
    second = get_skeleton(second_asset)

    return first.get_path_name() == second.get_path_name()