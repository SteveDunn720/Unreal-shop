import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal

import unreal

from .core import validate_file

log = logging.getLogger(__name__)

FBXImportType = Literal["static", "skeletal", "animation"]


def _set_fbx_options(
    obj: unreal.Object,
    options: Mapping[str, Any],
) -> None:
    """Apply editor properties to an FBX import settings object."""
    for name, value in options.items():
        obj.set_editor_property(name, value)


def _resolve_skeleton(
    skeleton: str | unreal.Skeleton | None,
) -> unreal.Skeleton | None:
    """Resolve a skeleton asset from an object or asset path."""
    if skeleton is None:
        return None

    if isinstance(skeleton, str):
        asset = unreal.load_asset(skeleton)

        if asset is None:
            raise ValueError(f"No skeleton found at {skeleton}")

        skeleton = asset

    if not isinstance(skeleton, unreal.Skeleton):
        raise TypeError("Expected an Unreal Skeleton asset.")

    return skeleton


def import_fbx_file(
    filepath: Path,
    destination_path: str,
    *,
    destination_name: str | None = None,
    import_type: FBXImportType = "skeletal",
    skeleton: str | unreal.Skeleton | None = None,
    materials: bool = False,
    textures: bool = False,
    morph_targets: bool = True,
    create_physics_asset: bool = False,
    combine_meshes: bool = False,
    sample_rate: int = 0,
    replace_existing: bool = False,
    replace_existing_settings: bool = False,
    save: bool = True,
    options: Mapping[str, Any] | None = None,
    mesh_options: Mapping[str, Any] | None = None,
    animation_options: Mapping[str, Any] | None = None,
) -> list[unreal.Object]:
    """Import an FBX file into the Unreal Content Browser.

    Args:
        filepath: Source FBX file.
        destination_path: Unreal content directory.
        destination_name: Optional imported asset name.
        import_type: Static, skeletal, or animation import.
        skeleton: Existing skeleton asset or asset path.
        materials: Import materials.
        textures: Import textures.
        morph_targets: Import skeletal mesh morph targets.
        create_physics_asset: Generate a physics asset.
        combine_meshes: Combine imported static meshes.
        sample_rate: Animation sample rate. Zero uses automatic sampling.
        replace_existing: Allow replacement of existing assets.
        replace_existing_settings: Replace saved import settings.
        save: Save imported assets to disk.
        options: Additional FbxImportUI properties.
        mesh_options: Additional mesh import properties.
        animation_options: Additional animation import properties.

    Returns:
        Unreal objects returned by the import task.
    """
    filepath = validate_file(filepath, extension=".fbx")

    destination_path = destination_path.rstrip("/")

    if not (
        destination_path == "/Game"
        or destination_path.startswith("/Game/")
    ):
        raise ValueError(
            f"Invalid Unreal content path: {destination_path}"
        )

    if sample_rate < 0:
        raise ValueError("Sample rate cannot be negative.")

    skeleton = _resolve_skeleton(skeleton)

    import_types = {
        "static": unreal.FBXImportType.FBXIT_STATIC_MESH,
        "skeletal": unreal.FBXImportType.FBXIT_SKELETAL_MESH,
        "animation": unreal.FBXImportType.FBXIT_ANIMATION,
    }

    if import_type not in import_types:
        raise ValueError(f"Invalid FBX import type: {import_type}")

    if import_type == "animation" and skeleton is None:
        raise ValueError("Animation imports require a skeleton.")

    settings = unreal.FbxImportUI()

    # General import settings.
    _set_fbx_options(
        settings,
        {
            "automated_import_should_detect_type": False,
            "mesh_type_to_import": import_types[import_type],
            "import_mesh": import_type != "animation",
            "import_as_skeletal": import_type != "static",
            "import_animations": import_type == "animation",
            "import_materials": (
                materials and import_type != "animation"
            ),
            "import_textures": (
                textures and import_type != "animation"
            ),
            "create_physics_asset": (
                create_physics_asset and import_type == "skeletal"
            ),
        },
    )

    if skeleton is not None:
        settings.set_editor_property("skeleton", skeleton)

    # Static mesh settings.
    if import_type == "static":
        mesh_data = settings.static_mesh_import_data

        _set_fbx_options(
            mesh_data,
            {
                "combine_meshes": combine_meshes,
            },
        )

        if mesh_options:
            _set_fbx_options(mesh_data, mesh_options)

    # Skeletal mesh settings.
    elif import_type == "skeletal":
        mesh_data = settings.skeletal_mesh_import_data

        _set_fbx_options(
            mesh_data,
            {
                "import_morph_targets": morph_targets,
                "update_skeleton_reference_pose": False,
                "use_t0_as_ref_pose": False,
            },
        )

        if mesh_options:
            _set_fbx_options(mesh_data, mesh_options)

    # Animation settings.
        # Animation settings.
    elif import_type == "animation":
        anim_data = settings.anim_sequence_import_data

        _set_fbx_options(
            anim_data,
            {
                "animation_length": (
                    unreal.FBXAnimationLengthImportType.FBXALIT_ANIMATED_KEY
                ),
                "use_default_sample_rate": False,
                "custom_sample_rate": sample_rate,
                "import_custom_attribute": True,
            },
        )

        if animation_options:
            _set_fbx_options(anim_data, animation_options)

    if options:
        _set_fbx_options(settings, options)

    # Configure the import task.
    task = unreal.AssetImportTask()

    _set_fbx_options(
        task,
        {
            "filename": filepath.resolve().as_posix(),
            "destination_path": destination_path,
            "destination_name": destination_name or filepath.stem,
            "automated": True,
            "replace_existing": replace_existing,
            "replace_existing_settings": replace_existing_settings,
            "save": save,
            "options": settings,
            "factory": unreal.FbxFactory(),
        },
    )

    # Execute the import.
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    asset_tools.import_asset_tasks([task])

    imported_assets = list(task.get_objects())

    if not imported_assets:
        raise RuntimeError(
            f"Failed to import FBX file at {filepath}"
        )

    log.info(
        f"Imported FBX file from {filepath} "
        f"to {destination_path}"
    )

    for asset in imported_assets:
        log.info(f"Imported asset: {asset.get_path_name()}")

    return imported_assets