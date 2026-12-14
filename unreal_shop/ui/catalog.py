from dataclasses import dataclass
from pathlib import Path

from unreal_shop.importer.data import AssetType


@dataclass(frozen=True)
class RigEntry:
    """Information about an available production rig."""

    name: str
    source: Path | None
    destination: str = "/Game/Testing"
    thumbnail: Path | None = None

    display_name: str | None = None
    asset_type: AssetType = "character"

    @property
    def label(self) -> str:
        """Return the name displayed to artists."""
        return self.display_name or self.name


@dataclass(frozen=True)
class AnimationEntry:
    name: str
    sequence: str
    character: str
    source: Path | None
    destination: str = "/Game/Testing/Animations"

    @property
    def asset_path(self) -> str:
        return f"{self.destination}/{self.name}"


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
