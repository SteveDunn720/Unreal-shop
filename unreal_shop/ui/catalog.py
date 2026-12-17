from dataclasses import dataclass
from pathlib import Path

from unreal_shop.types import AssetType
from unreal_shop.naming import (
    get_asset_name,
    resolve_character_code,
)


@dataclass(frozen=True)
class RigEntry:
    """Information about an available production rig."""

    name: str
    source: Path | None
    destination: str = "/Game/Testing"
    thumbnail: Path | None = None

    display_name: str | None = None
    asset_type: AssetType = "character"
    character_code: str | None = None

    @property
    def resolved_character_code(self) -> str:
        return resolve_character_code(
            self.name,
            self.character_code,
        )

    @property
    def label(self) -> str:
        return self.display_name or self.name

    @property
    def directory(self) -> str:
        return f"{self.destination.rstrip('/')}/{self.name}"

    @property
    def mesh_name(self) -> str:
        return get_asset_name(self.name, "skeletal_mesh")

    @property
    def skeleton_name(self) -> str:
        return get_asset_name(self.name, "skeleton")

    @property
    def physics_name(self) -> str:
        return get_asset_name(self.name, "physics_asset")

    @property
    def asset_path(self) -> str:
        return f"{self.directory}/{self.mesh_name}"

    @property
    def skeleton_path(self) -> str:
        return f"{self.directory}/{self.skeleton_name}"

    @property
    def physics_path(self) -> str:
        return f"{self.directory}/{self.physics_name}"


@dataclass(frozen=True)
class AnimationEntry:
    # Required fields
    name: str
    sequence: str
    character: str
    source: Path | None

    # Optional fields
    destination: str = "/Game/Testing/Animations"

    shot: str | None = None
    namespace: str | None = None

    frame_start: int | None = None
    frame_end: int | None = None
    export_start: int = 0

    export_model: bool = False

    character_code: str | None = None
    subshot: str | None = None
    instance: str | None = None

    @property
    def asset_name(self) -> str:
        return get_asset_name(
            self.name,
            "animation",
        )

    @property
    def asset_path(self) -> str:
        return f"{self.destination.rstrip('/')}/" f"{self.asset_name}"

    @property
    def duration_frames(self) -> int | None:
        if self.frame_start is None or self.frame_end is None:
            return None

        return self.frame_end - self.frame_start + 1
    @property
    def resolved_character_code(self) -> str:
        return resolve_character_code(
            self.character,
            self.character_code,
        )

    @property
    def shot_name(self) -> str:
        return self.shot or self.name

    @property
    def is_subshot(self) -> bool:
        return self.subshot is not None


RIGS = (
    RigEntry(
        "Thiago",
        Path(
            r"\\cs-samba.cs.byu.edu\job\lantern\Production\asset\Characters\thiago\publish\rig\thiago.fbx"
        ),
    ),
    RigEntry("Guard", None),
)
ANIMATIONS = (
    AnimationEntry(
        "A_thiago_testanim",
        "Testing",
        "Thiago",
        Path(
            r"J:\lantern\Production\shot\A_thiago_testanim\anim\fbx\A_thiago_testanim.fbx"
        ),
    ),
    AnimationEntry("A_guard_example", "Testing", "Guard", None),
    AnimationEntry("A_thiago_example", "SQ020", "Thiago", None),
)
