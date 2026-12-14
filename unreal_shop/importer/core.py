from collections.abc import Iterable
from pathlib import Path

import unreal

from unreal_shop.asset.core import asset_exists, save_asset
from unreal_shop.naming import get_asset_name
from unreal_shop.asset.material import Mesh


def get_asset_directory(
    name: str,
    destination: str,
) -> str:
    """Construct a production asset's content directory."""
    return f"{destination.rstrip('/')}/{name}"


def get_mesh_name(
    name: str,
    *,
    skeletal: bool = False,
) -> str:
    """Construct the default Unreal mesh name."""

    return get_asset_name(
        name,
        "skeletal_mesh" if skeletal else "static_mesh",
    )


def get_source_file(mesh: Mesh) -> Path | None:
    """Retrieve the original import filepath of a mesh."""
    import_data = mesh.get_editor_property("asset_import_data")

    if import_data is None:
        return None

    filename = import_data.get_first_filename()

    return Path(filename) if filename else None


def save_assets(
    assets: Iterable[unreal.Object],
) -> None:
    """Save a collection of unique Unreal assets."""
    saved = set()

    for asset in assets:
        path = asset.get_path_name()

        if path in saved:
            continue

        if not save_asset(asset):
            raise RuntimeError(f"Failed to save asset: {path}")

        saved.add(path)


def rename_imported_asset(
    asset: unreal.Object,
    directory: str,
    name: str,
) -> unreal.Object:
    """Rename an imported asset without replacing existing assets."""

    current_path = asset.get_path_name().split(".", 1)[0]
    destination_path = f"{directory.rstrip('/')}/{name}"

    # Already named correctly.
    if current_path == destination_path:
        return asset

    # Never overwrite another production asset.
    if asset_exists(destination_path):
        raise FileExistsError(
            f"Cannot rename {current_path}: " f"{destination_path} already exists."
        )

    subsystem = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)

    if not subsystem.rename_loaded_asset(
        asset,
        destination_path,
    ):
        raise RuntimeError(
            f"Failed to rename asset:\n"
            f"    Source: {current_path}\n"
            f"    Destination: {destination_path}"
        )

    return asset
