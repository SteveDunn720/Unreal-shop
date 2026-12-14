"""Editor-thread operations; independent of Qt."""

from time import perf_counter
from collections.abc import Callable, Iterable
import unreal
from unreal_shop.asset.core import asset_exists, resolve_asset
from unreal_shop.asset.skeletal import get_skeleton
from unreal_shop.importer.rig import import_rig, update_rig
from unreal_shop.io.fbx import import_fbx_file
from .catalog import RigEntry, AnimationEntry


from unreal_shop.backend.core import Result, attempt


def _source(entry):
    if entry.source is None or not entry.source.is_file():
        return None
    return entry.source


def sync(entry):
    unreal.EditorAssetLibrary.sync_browser_to_objects([entry.asset_path])


def load_rig(entry: RigEntry):
    source = _source(entry)
    if source is None:
        return Result(entry.name, "skipped", "No published FBX")
    fn = update_rig if asset_exists(entry.asset_path) else import_rig
    fn(
        name=entry.name,
        filepath=source,
        destination=entry.destination,
        asset_type=entry.asset_type,
    )
    return Result(entry.name, "ok")


def _skeleton(entry, rigs):
    rig = rigs[entry.character]
    return get_skeleton(rig.asset_path)


def _validate(entry, skeleton):
    if asset_exists(entry.asset_path):
        old = resolve_asset(entry.asset_path, unreal.AnimSequence)
        if get_skeleton(old).get_path_name() != skeleton.get_path_name():
            raise ValueError("Existing animation uses a different skeleton")


def _verify(entry, skeleton):
    asset = resolve_asset(entry.asset_path, unreal.AnimSequence)
    if get_skeleton(asset).get_path_name() != skeleton.get_path_name():
        raise RuntimeError("Imported animation uses a different skeleton")


def load_animation(entry: AnimationEntry, rigs: dict[str, RigEntry]):
    source = _source(entry)
    if source is None:
        return Result(entry.name, "skipped", "No published FBX")
    skeleton = _skeleton(entry, rigs)
    _validate(entry, skeleton)
    assets = import_fbx_file(
        filepath=source,
        destination_path=entry.destination,
        destination_name=entry.asset_name,
        import_type="animation",
        skeleton=skeleton,
        replace_existing=asset_exists(entry.asset_path),
        replace_existing_settings=True,
    )
    if not any(
        isinstance(a, unreal.AnimSequence)
        and a.get_path_name().split(".")[0] == entry.asset_path
        for a in assets
    ):
        raise RuntimeError("Expected animation not returned by importer")
    _verify(entry, skeleton)
    return Result(entry.name, "ok")


def _task(entry, skeleton):
    """Legacy FBX settings matching the original low-level animation importer."""
    ui = unreal.FbxImportUI()
    for key, value in dict(
        automated_import_should_detect_type=False,
        mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION,
        import_mesh=False,
        import_as_skeletal=True,
        import_animations=True,
        import_materials=False,
        import_textures=False,
        create_physics_asset=False,
        skeleton=skeleton,
    ).items():
        ui.set_editor_property(key, value)
    for key, value in dict(
        use_default_sample_rate=False,
        custom_sample_rate=0,
        import_custom_attribute=True,
        import_bone_tracks=True,
        animation_length=unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME,
    ).items():
        ui.anim_sequence_import_data.set_editor_property(key, value)
    task = unreal.AssetImportTask()
    for key, value in dict(
        filename=entry.source.resolve().as_posix(),
        destination_path=entry.destination,
        destination_name=entry.asset_name,
        automated=True,
        replace_existing=asset_exists(entry.asset_path),
        replace_existing_settings=True,
        save=True,
        options=ui,
        factory=unreal.FbxFactory(),
    ).items():
        task.set_editor_property(key, value)
    return task


def import_animations(
    entries: Iterable[AnimationEntry],
    rigs: dict[str, RigEntry],
    *,
    mode="sequential",
    report: Callable[[Result], None] | None = None,
):
    """Return per-entry results. Batch = one task-array call, not parallel threads."""
    if mode not in ("sequential", "batch"):
        raise ValueError(f"Unknown mode: {mode}")
    start = perf_counter()
    results = []

    def emit(result):
        results.append(result)
        if report:
            report(result)

    pending = []
    for entry in entries:
        if mode == "sequential":
            emit(attempt(entry.name, lambda: load_animation(entry, rigs)))
            continue
        try:
            if _source(entry) is None:
                emit(Result(entry.name, "skipped", "No published FBX"))
                continue
            skeleton = _skeleton(entry, rigs)
            _validate(entry, skeleton)
            pending.append((entry, skeleton, _task(entry, skeleton)))
        except Exception as exc:
            emit(Result(entry.name, "failed", str(exc)))
    if pending:
        try:
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(
                [t for _, _, t in pending]
            )
        except Exception as exc:
            unreal.log_warning(f"Batch import raised: {exc}")
        for entry, skeleton, task in pending:
            try:
                if not any(
                    isinstance(a, unreal.AnimSequence)
                    and a.get_path_name().split(".")[0] == entry.asset_path
                    for a in task.get_objects()
                ):
                    raise RuntimeError("Expected animation not returned by task")
                _verify(entry, skeleton)
                emit(Result(entry.name, "ok"))
            except Exception as exc:
                emit(Result(entry.name, "failed", str(exc)))
    return results, perf_counter() - start


def import_character_animations(
    character, entries, rigs, *, mode="sequential", include_rig=False, report=None
):
    start = perf_counter()
    results = []
    if include_rig:
        result = attempt(character, lambda: load_rig(rigs[character]))
        results.append(result)
        if report:
            report(result)
        if result.status != "ok":
            return results, perf_counter() - start
    animations, _ = import_animations(
        (a for a in entries if a.character == character), rigs, mode=mode, report=report
    )
    return results + animations, perf_counter() - start
