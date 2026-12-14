import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import unreal

from unreal_shop.asset.core import (
    asset_exists,
    create_directory,
    directory_exists,
    resolve_asset,
)
from unreal_shop.asset.skeletal import (
    get_skeleton,
    get_skeletal_meshes,
)
from unreal_shop.io.core import validate_file
from unreal_shop.io.fbx import import_fbx_file

from unreal_shop.naming import get_asset_name

from .core import (
    get_asset_directory,
    get_mesh_name,
    get_source_file,
    rename_imported_asset,
    save_assets,
)
from .data import AssetType, RigInfo

log = logging.getLogger(__name__)


def _build_rig_info(
    name: str,
    directory: str,
    meshes: list[unreal.SkeletalMesh],
    *,
    asset_type: AssetType = "generic",
    source_file: Path | None = None,
    primary_mesh: unreal.SkeletalMesh | None = None,
) -> RigInfo:
    """Construct rig information from existing skeletal meshes.

    All skeletal meshes belonging to a rig must share the
    same skeleton.
    """
    if not meshes:
        raise ValueError(f"No skeletal meshes found for rig: {name}")

    if primary_mesh is None:
        primary_mesh = meshes[0]

    if primary_mesh not in meshes:
        raise ValueError("Primary mesh must belong to the supplied meshes.")

    skeleton = get_skeleton(primary_mesh)
    skeleton_path = skeleton.get_path_name()

    for mesh in meshes:
        mesh_skeleton = get_skeleton(mesh)

        if mesh_skeleton.get_path_name() != skeleton_path:
            raise ValueError(
                f"Mesh {mesh.get_name()} uses a different " f"skeleton than rig {name}."
            )

    return RigInfo(
        name=name,
        directory=directory,
        asset_type=asset_type,
        source_file=source_file,
        skeleton=skeleton,
        skeletal_meshes=meshes,
        primary_mesh=primary_mesh,
    )


def _rename_generated_rig_assets(
    rig: RigInfo,
    imported_assets: list[unreal.Object],
    *,
    rename_skeleton: bool = True,
    rename_physics: bool = True,
) -> None:
    """Apply naming conventions to newly generated rig assets.

    Existing or externally supplied assets are left unchanged.
    """

    imported_paths = {asset.get_path_name() for asset in imported_assets}

    if rename_skeleton:
        skeleton = rig.skeleton

        if skeleton.get_path_name() in imported_paths:
            rename_imported_asset(
                asset=skeleton,
                directory=rig.directory,
                name=get_asset_name(
                    rig.name,
                    "skeleton",
                ),
            )

    if not rename_physics:
        return

    physics_assets = [
        asset for asset in rig.physics_assets if asset.get_path_name() in imported_paths
    ]

    for physics_asset in physics_assets:
        # Multiple physics assets may belong to
        # different meshes within the same rig.
        if len(physics_assets) > 1:
            log.warning(
                "Multiple physics assets generated for %s. "
                "Preserving their original names.",
                rig.name,
            )
            break

        rename_imported_asset(
            asset=physics_asset,
            directory=rig.directory,
            name=get_asset_name(
                rig.name,
                "physics_asset",
            ),
        )


def rig_exists(
    name: str,
    destination: str,
    *,
    mesh_name: str | None = None,
) -> bool:
    """Return whether the primary skeletal mesh for a rig exists.

    Args:
        name: Production name of the rig.
        destination: Parent Unreal content directory.
        mesh_name: Optional override of the primary mesh name.
    """
    directory = get_asset_directory(name, destination)
    mesh_name = mesh_name or get_mesh_name(name, skeletal=True)

    return asset_exists(f"{directory}/{mesh_name}")


def get_rig(
    name: str,
    destination: str,
    *,
    asset_type: AssetType = "generic",
    mesh_name: str | None = None,
) -> RigInfo:
    """Retrieve rig information from existing Unreal assets.

    Args:
        name: Production name of the rig.
        destination: Parent Unreal content directory.
        asset_type: Production classification of the asset.
        mesh_name: Optional override of the primary mesh name.

    Returns:
        Information about the existing rig.
    """
    directory = get_asset_directory(name, destination)
    mesh_name = mesh_name or get_mesh_name(name, skeletal=True)

    if not directory_exists(directory):
        raise FileNotFoundError(f"Rig directory does not exist: {directory}")

    primary_mesh = resolve_asset(
        f"{directory}/{mesh_name}",
        unreal.SkeletalMesh,
    )

    skeleton = get_skeleton(primary_mesh)
    skeleton_path = skeleton.get_path_name()

    meshes = get_skeletal_meshes(
        directory,
        recursive=False,
    )

    # Only include meshes belonging to the same skeleton.
    meshes = [
        mesh for mesh in meshes if get_skeleton(mesh).get_path_name() == skeleton_path
    ]

    if primary_mesh not in meshes:
        meshes.insert(0, primary_mesh)

    return _build_rig_info(
        name=name,
        directory=directory,
        meshes=meshes,
        asset_type=asset_type,
        source_file=get_source_file(primary_mesh),
        primary_mesh=primary_mesh,
    )


def import_rig(
    name: str,
    filepath: Path,
    destination: str,
    *,
    asset_type: AssetType = "generic",
    mesh_name: str | None = None,
    skeleton: str | unreal.Skeleton | None = None,
    morph_targets: bool = True,
    materials: bool = False,
    textures: bool = False,
    create_physics_asset: bool = False,
    rename_generated_assets: bool = True,
    save: bool = True,
    options: Mapping[str, Any] | None = None,
    mesh_options: Mapping[str, Any] | None = None,
) -> RigInfo:
    """Import a skeletal rig and return its asset information.

    Args:
        name: Production name of the rig.
        filepath: Source FBX file.
        destination: Parent Unreal content directory.
        asset_type: Production classification of the asset.
        mesh_name: Override the default skeletal mesh name.
        skeleton: Optional existing skeleton to reuse.
        morph_targets: Import blendshapes as morph targets.
        materials: Import materials from the FBX.
        textures: Import textures from the FBX.
        create_physics_asset: Generate a physics asset.
        save: Save imported assets to disk.
        options: Additional FBX import options.
        mesh_options: Additional skeletal mesh import options.

    Returns:
        Information about the imported rig.

    Raises:
        FileExistsError: If the rig already exists.
        RuntimeError: If the expected skeletal mesh is not imported.
    """
    filepath = validate_file(filepath, extension=".fbx")

    directory = get_asset_directory(name, destination)
    mesh_name = mesh_name or get_mesh_name(name, skeletal=True)

    if rig_exists(
        name=name,
        destination=destination,
        mesh_name=mesh_name,
    ):
        raise FileExistsError(
            f"Rig already exists: {name}. " "Use update_rig() instead."
        )

    create_directory(directory)

    if skeleton is not None:
        skeleton = resolve_asset(
            skeleton,
            unreal.Skeleton,
        )

    import_options = dict(options or {})

    # Keep the import restricted to skeletal geometry.
    import_options.update(
        {
            "automated_import_should_detect_type": False,
            "mesh_type_to_import": (unreal.FBXImportType.FBXIT_SKELETAL_MESH),
            "import_mesh": True,
            "import_as_skeletal": True,
            "import_animations": False,
            "skeleton": skeleton,
        }
    )

    assets = import_fbx_file(
        filepath=filepath,
        destination_path=directory,
        destination_name=mesh_name,
        import_type="skeletal",
        skeleton=skeleton,
        morph_targets=morph_targets,
        materials=materials,
        textures=textures,
        create_physics_asset=create_physics_asset,
        replace_existing=False,
        save=False,
        options=import_options,
        mesh_options=mesh_options,
    )

    meshes = [asset for asset in assets if isinstance(asset, unreal.SkeletalMesh)]

    if not meshes:
        raise RuntimeError(f"No skeletal meshes were imported from {filepath}")

    primary_mesh = next(
        (mesh for mesh in meshes if mesh.get_name() == mesh_name),
        None,
    )

    if primary_mesh is None:
        raise RuntimeError(f"Expected primary mesh {mesh_name} was not imported.")

    rig = _build_rig_info(
        name=name,
        directory=directory,
        meshes=meshes,
        asset_type=asset_type,
        source_file=filepath,
        primary_mesh=primary_mesh,
    )

    # Validate that the supplied skeleton was reused.

    if skeleton is not None:
        if rig.skeleton_path != skeleton.get_path_name():
            raise RuntimeError(f"The requested skeleton was not reused for {name}.")

    # Apply naming conventions to newly generated assets.
    if rename_generated_assets:
        _rename_generated_rig_assets(
            rig=rig,
            imported_assets=assets,
            rename_skeleton=skeleton is None,
            rename_physics=create_physics_asset,
        )

        # Rebuild rig information after asset renaming.
        rig = _build_rig_info(
            name=name,
            directory=directory,
            meshes=meshes,
            asset_type=asset_type,
            source_file=filepath,
            primary_mesh=primary_mesh,
        )

    if save:
        save_assets(
            [
                *assets,
                rig.skeleton,
                *rig.physics_assets,
            ]
        )
    log.info(f"Imported {asset_type} rig: {name} " f"from {filepath}")

    return rig


def update_rig(
    name: str,
    filepath: Path,
    destination: str,
    *,
    asset_type: AssetType = "generic",
    mesh_name: str | None = None,
    morph_targets: bool = True,
    preserve_materials: bool = True,
    preserve_physics_asset: bool = True,
    strict_materials: bool = False,
    save: bool = True,
    options: Mapping[str, Any] | None = None,
    mesh_options: Mapping[str, Any] | None = None,
) -> RigInfo:
    """Update an existing rig while reusing its skeleton.

    Args:
        name: Production name of the rig.
        filepath: Updated source FBX file.
        destination: Parent Unreal content directory.
        asset_type: Production classification of the asset.
        mesh_name: Optional override of the primary mesh name.
        morph_targets: Import blendshapes as morph targets.
        preserve_materials: Preserve existing material assignments.
        preserve_physics_asset: Preserve the existing physics asset.
        strict_materials: Raise an error if an original material
            slot is missing from the updated mesh.
        save: Save updated assets to disk.
        options: Additional FBX import options.
        mesh_options: Additional skeletal mesh import options.

    Returns:
        Information about the updated rig.

    Note:
        Currently only supports updating single-mesh rigs.
        Import operations are not transactional.
    """
    filepath = validate_file(filepath, extension=".fbx")

    rig = get_rig(
        name=name,
        destination=destination,
        asset_type=asset_type,
        mesh_name=mesh_name,
    )

    if len(rig.skeletal_meshes) != 1:
        raise NotImplementedError("Updating multiple-mesh rigs is not supported yet.")

    mesh = rig.skeletal_mesh
    mesh_name = mesh.get_name()
    mesh_path = mesh.get_path_name()
    skeleton_path = rig.skeleton_path

    # Capture existing material assignments using AssetInfo.
    assignments = rig.get_material_assignments() if preserve_materials else {}

    # Capture the existing physics asset.
    physics_asset = None

    if preserve_physics_asset:
        physics_asset = mesh.get_editor_property("physics_asset")

    # Configure the import to reuse the existing skeleton
    # without importing animation, materials, or textures.
    import_options = dict(options or {})

    import_options.update(
        {
            "automated_import_should_detect_type": False,
            "mesh_type_to_import": (unreal.FBXImportType.FBXIT_SKELETAL_MESH),
            "import_mesh": True,
            "import_as_skeletal": True,
            "import_animations": False,
            "import_materials": False,
            "import_textures": False,
            "create_physics_asset": False,
            "skeleton": rig.skeleton,
        }
    )

    if preserve_physics_asset:
        import_options["physics_asset"] = physics_asset

    # Prevent the importer from explicitly replacing the
    # skeleton's existing reference pose.
    skeletal_options = dict(mesh_options or {})

    skeletal_options.update(
        {
            "update_skeleton_reference_pose": False,
            "use_t0_as_ref_pose": False,
        }
    )

    # Import the updated geometry.
    assets = import_fbx_file(
        filepath=filepath,
        destination_path=rig.directory,
        destination_name=mesh_name,
        import_type="skeletal",
        skeleton=rig.skeleton,
        morph_targets=morph_targets,
        materials=False,
        textures=False,
        create_physics_asset=False,
        replace_existing=True,
        replace_existing_settings=True,
        save=False,
        options=import_options,
        mesh_options=skeletal_options,
    )

    meshes = [asset for asset in assets if isinstance(asset, unreal.SkeletalMesh)]

    if len(meshes) != 1:
        raise RuntimeError(
            f"Expected one skeletal mesh when updating {name}, "
            f"but received {len(meshes)}."
        )

    mesh = meshes[0]

    # Validate that the original mesh asset was updated.
    if mesh.get_path_name() != mesh_path:
        raise RuntimeError(
            f"The updated mesh does not match the original asset.\n"
            f"Expected: {mesh_path}\n"
            f"Received: {mesh.get_path_name()}"
        )

    # Validate that the original skeleton was reused.
    updated_skeleton = get_skeleton(mesh)

    if updated_skeleton.get_path_name() != skeleton_path:
        raise RuntimeError(f"Skeleton changed while updating rig: {name}")

    # Restore the original physics asset assignment.
    if preserve_physics_asset:
        mesh.set_editor_property(
            "physics_asset",
            physics_asset,
        )

    updated_rig = _build_rig_info(
        name=name,
        directory=rig.directory,
        meshes=meshes,
        asset_type=asset_type,
        source_file=filepath,
        primary_mesh=mesh,
    )

    # Restore material assignments using AssetInfo.
    if preserve_materials:
        updated_rig.restore_material_assignments(
            assignments,
            strict=strict_materials,
            save=False,
        )

    if save:
        save_assets(
            [
                *assets,
                updated_rig.skeleton,
                *updated_rig.physics_assets,
            ]
        )

    log.info(f"Updated {asset_type} rig: {name} " f"from {filepath}")

    return updated_rig
