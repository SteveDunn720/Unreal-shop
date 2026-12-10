from collections.abc import Iterable
from pathlib import Path

import unreal

from unreal_shop.asset.core import save_asset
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
    """Construct the default name for a mesh."""
    prefix = "SK" if skeletal else "SM"

    return f"{prefix}_{name}"


def get_source_file(mesh: Mesh) -> Path | None:
    """Retrieve the original import filepath of a mesh."""
    import_data = mesh.get_editor_property(
        "asset_import_data"
    )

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