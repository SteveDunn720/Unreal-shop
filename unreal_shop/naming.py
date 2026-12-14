from typing import Literal

AssetKind = Literal[
    "skeletal_mesh",
    "skeleton",
    "physics_asset",
    "static_mesh",
    "animation",
    "animation_montage",
    "animation_blueprint",
    "level_sequence",
    "material",
    "material_instance",
    "texture",
]

ASSET_PREFIXES: dict[AssetKind, str] = {
    "skeletal_mesh": "SK_",
    "skeleton": "SKEL_",
    "physics_asset": "PHYS_",
    "static_mesh": "SM_",
    "animation": "AS_",
    "animation_montage": "AM_",
    "animation_blueprint": "ABP_",
    "level_sequence": "LS_",
    "material": "M_",
    "material_instance": "MI_",
    "texture": "T_",
}


def get_asset_name(
    name: str,
    asset_kind: AssetKind,
) -> str:
    """Apply the appropriate Unreal asset prefix."""

    prefix = ASSET_PREFIXES[asset_kind]

    if name.startswith(prefix):
        return name

    return f"{prefix}{name}"
