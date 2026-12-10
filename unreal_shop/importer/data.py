from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import unreal

from unreal_shop.asset.material import (
    Mesh,
    MaterialAssignments,
    collect_materials,
    get_material_assignments,
    get_material_slots,
    set_material_assignments,
    MaterialSlotInfo,
)


AssetType = Literal[
    "character",
    "prop",
    "creature",
    "environment",
    "vehicle",
    "generic",
]


@dataclass(kw_only=True)
class AssetInfo:
    """Base information for a production asset."""

    name: str
    directory: str

    asset_type: AssetType = "generic"
    source_file: Path | None = None
    primary_mesh: Mesh | None = None

    @property
    def meshes(self) -> list[Mesh]:
        """Return all meshes belonging to the asset."""
        raise NotImplementedError

    @property
    def mesh(self) -> Mesh:
        """Return the primary mesh."""
        if self.primary_mesh is not None:
            return self.primary_mesh

        if not self.meshes:
            raise ValueError(f"No meshes found for {self.name}")

        return self.meshes[0]

    @property
    def mesh_paths(self) -> list[str]:
        """Return the paths of all meshes."""
        return [
            mesh.get_path_name()
            for mesh in self.meshes
        ]

    @property
    def materials(self) -> list[unreal.MaterialInterface]:
        """Return all unique materials used by the asset."""
        return collect_materials(self.meshes)

    @property
    def material_slots(
        self,
    ) -> dict[str, list[MaterialSlotInfo]]:
        """Return material slot information for every mesh."""
        return {
            mesh.get_path_name(): get_material_slots(mesh)
            for mesh in self.meshes
        }

    def get_material_assignments(
        self,
    ) -> dict[str, MaterialAssignments]:
        """Capture material assignments for every mesh."""
        return {
            mesh.get_path_name(): get_material_assignments(mesh)
            for mesh in self.meshes
        }

    def restore_material_assignments(
        self,
        assignments: dict[str, MaterialAssignments],
        *,
        strict: bool = False,
        save: bool = False,
    ) -> None:
        """Restore previously captured material assignments."""
        for mesh in self.meshes:
            mesh_path = mesh.get_path_name()

            if mesh_path not in assignments:
                continue

            set_material_assignments(
                mesh,
                assignments[mesh_path],
                strict=strict,
                save=save,
            )


@dataclass(kw_only=True)
class StaticAssetInfo(AssetInfo):
    """Information about a static production asset."""

    static_meshes: list[unreal.StaticMesh]

    @property
    def meshes(self) -> list[Mesh]:
        return list(self.static_meshes)

    @property
    def static_mesh(self) -> unreal.StaticMesh:
        """Return the primary static mesh."""
        mesh = self.mesh

        if not isinstance(mesh, unreal.StaticMesh):
            raise TypeError("Primary mesh is not a static mesh.")

        return mesh


@dataclass(kw_only=True)
class RigInfo(AssetInfo):
    """Information about a skeletal production asset."""

    skeleton: unreal.Skeleton
    skeletal_meshes: list[unreal.SkeletalMesh]

    @property
    def meshes(self) -> list[Mesh]:
        return list(self.skeletal_meshes)

    @property
    def skeletal_mesh(self) -> unreal.SkeletalMesh:
        """Return the primary skeletal mesh."""
        mesh = self.mesh

        if not isinstance(mesh, unreal.SkeletalMesh):
            raise TypeError("Primary mesh is not a skeletal mesh.")

        return mesh

    @property
    def skeleton_path(self) -> str:
        """Return the skeleton's asset path."""
        return self.skeleton.get_path_name()

    @property
    def physics_assets(self) -> list[unreal.PhysicsAsset]:
        """Return unique physics assets assigned to the rig."""
        assets = {}

        for mesh in self.skeletal_meshes:
            asset = mesh.get_editor_property("physics_asset")

            if asset is not None:
                assets[asset.get_path_name()] = asset

        return list(assets.values())