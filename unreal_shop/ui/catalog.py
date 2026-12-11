"""Temporary production catalog; replace with a Lantern provider later."""
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RigEntry:
    name: str
    source: Path | None
    destination: str = '/Game/Testing'
    thumbnail: Path | None = None

    @property
    def asset_path(self) -> str:
        return f'{self.destination}/{self.name}/SK_{self.name}'


@dataclass(frozen=True)
class AnimationEntry:
    name: str
    sequence: str
    character: str
    source: Path | None
    destination: str = '/Game/Testing/Animations'

    @property
    def asset_path(self) -> str:
        return f'{self.destination}/{self.name}'


RIGS = (
    RigEntry('Thiago', Path(r'\\cs-samba.cs.byu.edu\job\lantern\Production\asset\Characters\thiago\publish\rig\thiago.fbx')),
    RigEntry('Guard', None),
)
ANIMATIONS = (
    AnimationEntry('A_thiago_testanim', 'Testing', 'Thiago', Path(r'J:\lantern\Production\shot\A_thiago_testanim\anim\fbx\A_thiago_testanim.fbx')),
    AnimationEntry('A_guard_example', 'Testing', 'Guard', None),
    AnimationEntry('A_thiago_example', 'SQ020', 'Thiago', None),
)
