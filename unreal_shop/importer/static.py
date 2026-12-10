import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import unreal

from unreal_shop.asset.core import (
    asset_exists,
    create_directory,
    resolve_asset,
)
from unreal_shop.asset.static import get_static_meshes
from unreal_shop.io.core import validate_file
from unreal_shop.io.fbx import import_fbx_file

from .core import (
    get_asset_directory,
    get_mesh_name,
    get_source_file,
    save_assets,
)
from .data import AssetType, StaticAssetInfo

log = logging.getLogger(__name__)


def static_asset_exists(
    name: str,
    destination: str,
    *,
    mesh_name: str | None = None,
) -> bool:
    """Return whether a static asset exists."""
    directory = get_asset_directory(name, destination)
    mesh_name = mesh_name or get_mesh_name(name)

    return asset_exists(f"{directory}/{mesh_name}")


def get_static_asset(
    name: str,
    destination: str,
    *,
    asset_type: AssetType = "generic",
    mesh_name: str | None = None,
) -> StaticAssetInfo:
    """Retrieve information about an existing static asset."""
    directory = get_asset_directory(name, destination)
    mesh_name = mesh_name or get_mesh_name(name)

    primary_mesh = resolve_asset(
        f"{directory}/{mesh_name}",
        unreal.StaticMesh,
    )

    meshes = get_static_meshes(
        directory,
        recursive=False,
    )

    return StaticAssetInfo(
        name=name,
        directory=directory,
        asset_type=asset_type,
        source_file=get_source_file(primary_mesh),
        static_meshes=meshes,
        primary_mesh=primary_mesh,
    )


def import_static_asset(
    name: str,
    filepath: Path,
    destination: str,
    *,
    asset_type: AssetType = "generic",
    mesh_name: str | None = None,
    combine_meshes: bool = True,
    materials: bool = False,
    textures: bool = False,
    save: bool = True,
    options: Mapping[str, Any] | None = None,
    mesh_options: Mapping[str, Any] | None = None,
) -> StaticAssetInfo:
    """Import a static production asset."""
    filepath = validate_file(filepath, extension=".fbx")

    directory = get_asset_directory(name, destination)
    mesh_name = mesh_name or get_mesh_name(name)

    if asset_exists(f"{directory}/{mesh_name}"):
        raise FileExistsError(
            f"Static asset already exists: {name}"
        )

    create_directory(directory)

    assets = import_fbx_file(
        filepath=filepath,
        destination_path=directory,
        destination_name=mesh_name,
        import_type="static",
        combine_meshes=combine_meshes,
        materials=materials,
        textures=textures,
        replace_existing=False,
        save=False,
        options=options,
        mesh_options=mesh_options,
    )

    meshes = [
        asset
        for asset in assets
        if isinstance(asset, unreal.StaticMesh)
    ]

    primary_mesh = next(
        (
            mesh
            for mesh in meshes
            if mesh.get_name() == mesh_name
        ),
        None,
    )

    if primary_mesh is None:
        raise RuntimeError(
            f"Expected static mesh {mesh_name} was not imported."
        )

    result = StaticAssetInfo(
        name=name,
        directory=directory,
        asset_type=asset_type,
        source_file=filepath,
        static_meshes=meshes,
        primary_mesh=primary_mesh,
    )

    if save:
        save_assets(assets)

    log.info(f"Imported static asset: {name}")

    return result

def update_static_asset(
    name: str,
    filepath: Path,
    destination: str,
    *,
    asset_type: AssetType = "generic",
    mesh_name: str | None = None,
    preserve_materials: bool = True,
    save: bool = True,
    options: Mapping[str, Any] | None = None,
    mesh_options: Mapping[str, Any] | None = None,
) -> StaticAssetInfo:
    """Update an existing static asset."""
    filepath = validate_file(filepath, extension=".fbx")

    asset = get_static_asset(
        name,
        destination,
        asset_type=asset_type,
        mesh_name=mesh_name,
    )

    if len(asset.static_meshes) != 1:
        raise NotImplementedError(
            "Multi-mesh updates are not supported yet."
        )

    assignments = (
        asset.get_material_assignments()
        if preserve_materials
        else {}
    )

    mesh_path = asset.static_mesh.get_path_name()

    imported_assets = import_fbx_file(
        filepath=filepath,
        destination_path=asset.directory,
        destination_name=asset.static_mesh.get_name(),
        import_type="static",
        combine_meshes=True,
        materials=False,
        textures=False,
        replace_existing=True,
        replace_existing_settings=True,
        save=False,
        options=options,
        mesh_options=mesh_options,
    )

    meshes = [
        item
        for item in imported_assets
        if isinstance(item, unreal.StaticMesh)
    ]

    if (
        len(meshes) != 1
        or meshes[0].get_path_name() != mesh_path
    ):
        raise RuntimeError(
            "Updated mesh does not match the original asset."
        )

    result = StaticAssetInfo(
        name=name,
        directory=asset.directory,
        asset_type=asset_type,
        source_file=filepath,
        static_meshes=meshes,
        primary_mesh=meshes[0],
    )

    if preserve_materials:
        result.restore_material_assignments(assignments)

    if save:
        save_assets(imported_assets)

    log.info(f"Updated static asset: {name}")

    return result