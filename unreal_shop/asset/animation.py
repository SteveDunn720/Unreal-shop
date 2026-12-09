import logging

import unreal

from .core import get_assets, resolve_asset
from .skeletal import get_skeleton, share_skeleton

log = logging.getLogger(__name__)


def get_animation(
    asset: str | unreal.AnimSequence,
) -> unreal.AnimSequence:
    """Resolve an animation sequence."""
    return resolve_asset(asset, unreal.AnimSequence)


def get_animations(
    directory: str = "/Game",
    *,
    recursive: bool = True,
    skeleton: str | unreal.Object | None = None,
) -> list[unreal.AnimSequence]:
    """Return animations, optionally filtered by skeleton."""
    animations = get_assets(
        directory,
        recursive=recursive,
        asset_type=unreal.AnimSequence,
    )

    if skeleton is None:
        return animations

    skeleton = get_skeleton(skeleton)

    return [
        animation
        for animation in animations
        if share_skeleton(animation, skeleton)
    ]


def get_animation_duration(
    animation: str | unreal.AnimSequence,
) -> float:
    """Return the duration of an animation in seconds."""
    animation = get_animation(animation)

    return animation.get_play_length()