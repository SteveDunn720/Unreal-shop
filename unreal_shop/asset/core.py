import logging
from typing import TypeVar

import unreal

log = logging.getLogger(__name__)

T = TypeVar("T", bound=unreal.Object)


def get_asset_subsystem() -> unreal.EditorAssetSubsystem:
    """Return the Unreal editor asset subsystem."""
    return unreal.get_editor_subsystem(
        unreal.EditorAssetSubsystem
    )


def asset_exists(asset_path: str) -> bool:
    """Return whether an asset exists."""
    return get_asset_subsystem().does_asset_exist(asset_path)


def directory_exists(directory: str) -> bool:
    """Return whether a content directory exists."""
    return get_asset_subsystem().does_directory_exist(directory)


def load_asset(
    asset_path: str,
    asset_type: type[T] = unreal.Object,
) -> T:
    """Load an asset and optionally validate its type."""
    asset = get_asset_subsystem().load_asset(asset_path)

    if asset is None:
        raise FileNotFoundError(
            f"No asset was found at {asset_path}"
        )

    if not isinstance(asset, asset_type):
        raise TypeError(
            f"Expected {asset_type.__name__} at {asset_path}, "
            f"found {type(asset).__name__}"
        )

    return asset


def resolve_asset(
    asset: str | T,
    asset_type: type[T] = unreal.Object,
) -> T:
    """Resolve an asset from an object or content path."""
    if isinstance(asset, str):
        return load_asset(asset, asset_type)

    if not isinstance(asset, asset_type):
        raise TypeError(
            f"Expected {asset_type.__name__}, "
            f"found {type(asset).__name__}"
        )

    return asset


def get_asset_path(asset: unreal.Object) -> str:
    """Return the full object path of an asset."""
    return asset.get_path_name()


def get_asset_name(asset: str | unreal.Object) -> str:
    """Return the name of an asset."""
    return resolve_asset(asset).get_name()


def get_asset_type(asset: str | unreal.Object) -> str:
    """Return the Unreal class name of an asset."""
    return resolve_asset(asset).get_class().get_name()


def create_directory(directory: str) -> str:
    """Create a content directory if it does not exist."""
    if directory_exists(directory):
        return directory

    if not get_asset_subsystem().make_directory(directory):
        raise RuntimeError(
            f"Failed to create directory: {directory}"
        )

    log.info(f"Created directory: {directory}")

    return directory


def get_asset_paths(
    directory: str = "/Game",
    *,
    recursive: bool = True,
) -> list[str]:
    """Return asset paths within a content directory."""
    if not directory_exists(directory):
        raise FileNotFoundError(
            f"No content directory found at {directory}"
        )

    paths = get_asset_subsystem().list_assets(
        directory,
        recursive=recursive,
        include_folder=False,
    )

    return list(paths)


def get_assets(
    directory: str = "/Game",
    *,
    recursive: bool = True,
    asset_type: type[T] = unreal.Object,
) -> list[T]:
    """Load assets within a directory, optionally filtered by type."""
    assets: list[T] = []

    for path in get_asset_paths(directory, recursive=recursive):
        asset = get_asset_subsystem().load_asset(path)

        if isinstance(asset, asset_type):
            assets.append(asset)

    return assets


def save_asset(
    asset: str | unreal.Object,
    *,
    only_if_dirty: bool = True,
) -> bool:
    """Save an asset to disk."""
    asset = resolve_asset(asset)

    success = get_asset_subsystem().save_loaded_asset(
        asset,
        only_if_is_dirty=only_if_dirty,
    )

    if success:
        log.info(f"Saved asset: {asset.get_path_name()}")

    return success


def rename_asset(
    asset: str | unreal.Object,
    destination_path: str,
) -> unreal.Object:
    """Rename or move an asset."""
    asset = resolve_asset(asset)

    if asset_exists(destination_path):
        raise FileExistsError(
            f"Asset already exists at {destination_path}"
        )

    success = get_asset_subsystem().rename_loaded_asset(
        asset,
        destination_path,
    )

    if not success:
        raise RuntimeError(
            f"Failed to rename asset to {destination_path}"
        )

    log.info(f"Renamed asset: {destination_path}")

    return asset


def duplicate_asset(
    asset: str | unreal.Object,
    destination_path: str,
) -> unreal.Object:
    """Duplicate an asset to a new content path."""
    asset = resolve_asset(asset)

    if asset_exists(destination_path):
        raise FileExistsError(
            f"Asset already exists at {destination_path}"
        )

    result = get_asset_subsystem().duplicate_loaded_asset(
        asset,
        destination_path,
    )

    if result is None:
        raise RuntimeError(
            f"Failed to duplicate asset to {destination_path}"
        )

    log.info(f"Duplicated asset: {destination_path}")

    return result