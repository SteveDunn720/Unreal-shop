from typing import Literal
import re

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



def resolve_character_code(
    character: str,
    character_code: str | None = None,
) -> str:
    """Resolve a supplied character code or generate a fallback."""

    if character_code and character_code.strip():
        code = character_code.strip().upper()
    else:
        code = re.sub(
            r"[^A-Za-z0-9]",
            "",
            character,
        )[:3].upper()

    if not re.fullmatch(r"[A-Z0-9]+", code):
        raise ValueError(
            f"Invalid character code for {character!r}: {code!r}"
        )

    return code