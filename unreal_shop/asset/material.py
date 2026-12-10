import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TypeAlias

import unreal

from .core import resolve_asset, save_asset

log = logging.getLogger(__name__)

Mesh: TypeAlias = unreal.StaticMesh | unreal.SkeletalMesh
Material: TypeAlias = unreal.MaterialInterface
MaterialAssignments: TypeAlias = dict[str, Material | None]


@dataclass
class MaterialSlotInfo:
    """Information about a mesh material slot."""

    index: int
    name: str
    material: Material | None
    imported_name: str

    @property
    def material_path(self) -> str | None:
        """Return the assigned material's asset path."""
        if self.material is None:
            return None

        return self.material.get_path_name()


def resolve_mesh(mesh: str | Mesh) -> Mesh:
    """Resolve a static or skeletal mesh."""
    mesh = resolve_asset(mesh)

    if not isinstance(
        mesh,
        (unreal.StaticMesh, unreal.SkeletalMesh),
    ):
        raise TypeError(
            f"Expected a mesh, found {type(mesh).__name__}"
        )

    return mesh


def _get_material_property(mesh: Mesh) -> str:
    """Return the appropriate material array property."""
    if isinstance(mesh, unreal.SkeletalMesh):
        return "materials"

    if isinstance(mesh, unreal.StaticMesh):
        return "static_materials"

    raise TypeError(f"Unsupported mesh type: {type(mesh).__name__}")


def get_material_slots(
    mesh: str | Mesh,
) -> list[MaterialSlotInfo]:
    """Return information about all material slots on a mesh."""
    mesh = resolve_mesh(mesh)

    slots = mesh.get_editor_property(
        _get_material_property(mesh)
    )

    return [
        MaterialSlotInfo(
            index=index,
            name=str(
                slot.get_editor_property("material_slot_name")
            ),
            material=slot.get_editor_property(
                "material_interface"
            ),
            imported_name=str(
                slot.get_editor_property(
                    "imported_material_slot_name"
                )
            ),
        )
        for index, slot in enumerate(slots)
    ]


def get_materials(
    mesh: str | Mesh,
) -> list[Material]:
    """Return unique materials assigned to a mesh."""
    materials = {}

    for slot in get_material_slots(mesh):
        if slot.material is not None:
            materials[slot.material_path] = slot.material

    return list(materials.values())


def collect_materials(
    meshes: Sequence[str | Mesh],
) -> list[Material]:
    """Collect unique materials across multiple meshes."""
    materials = {}

    for mesh in meshes:
        for material in get_materials(mesh):
            materials[material.get_path_name()] = material

    return list(materials.values())


def get_material_assignments(
    mesh: str | Mesh,
) -> MaterialAssignments:
    """Return material assignments indexed by slot name."""
    assignments = {}

    for slot in get_material_slots(mesh):
        if slot.name in assignments:
            raise ValueError(
                f"Duplicate material slot name: {slot.name}"
            )

        assignments[slot.name] = slot.material

    return assignments


def set_material_assignments(
    mesh: str | Mesh,
    assignments: Mapping[str, str | Material | None],
    *,
    strict: bool = False,
    save: bool = False,
) -> list[str]:
    """Apply materials to a mesh by material slot name.

    Args:
        mesh: Static or skeletal mesh.
        assignments: Material slot names mapped to materials.
        strict: Raise an error if a slot does not exist.
        save: Save the modified mesh.

    Returns:
        Names of the modified material slots.
    """
    mesh = resolve_mesh(mesh)

    property_name = _get_material_property(mesh)
    slots = mesh.get_editor_property(property_name)

    slot_indices = {}

    for index, slot in enumerate(slots):
        name = str(
            slot.get_editor_property("material_slot_name")
        )

        if name in slot_indices:
            raise ValueError(f"Duplicate material slot: {name}")

        slot_indices[name] = index

    missing = set(assignments) - set(slot_indices)

    if missing:
        message = f"Material slots not found: {sorted(missing)}"

        if strict:
            raise ValueError(message)

        log.warning(message)

    # Resolve all materials before modifying the mesh.
    resolved = {
        name: (
            resolve_asset(material, unreal.MaterialInterface)
            if material is not None
            else None
        )
        for name, material in assignments.items()
        if name in slot_indices
    }

    modified_slots = []

    for name, material in resolved.items():
        index = slot_indices[name]

        slots[index].set_editor_property(
            "material_interface",
            material,
        )

        modified_slots.append(name)

    if modified_slots:
        mesh.set_editor_property(property_name, slots)

        if save:
            save_asset(mesh)

    return modified_slots


def set_material(
    mesh: str | Mesh,
    slot_name: str,
    material: str | Material | None,
    *,
    save: bool = False,
) -> None:
    """Assign a material to an individual material slot."""
    set_material_assignments(
        mesh,
        {slot_name: material},
        strict=True,
        save=save,
    )


def replace_material(
    mesh: str | Mesh,
    old_material: str | Material,
    new_material: str | Material,
    *,
    save: bool = False,
) -> list[str]:
    """Replace every occurrence of a material on a mesh."""
    old_material = resolve_asset(
        old_material,
        unreal.MaterialInterface,
    )

    new_material = resolve_asset(
        new_material,
        unreal.MaterialInterface,
    )

    assignments = {
        slot.name: new_material
        for slot in get_material_slots(mesh)
        if slot.material_path == old_material.get_path_name()
    }

    return set_material_assignments(
        mesh,
        assignments,
        save=save,
    )