"""Adapter to the existing editor-thread operations."""
from .core import ImporterBackend
from unreal_shop.asset.core import asset_exists
from unreal_shop.ui import operations as ops


class UnrealBackend(ImporterBackend):
    def asset_exists(self, path):
        return asset_exists(path)

    def load_rig(self, entry):
        return ops.load_rig(entry)

    def load_animation(self, entry, rigs):
        return ops.load_animation(entry, rigs)

    def sync(self, entry):
        ops.sync(entry)

    def import_animations(self, entries, rigs, *, mode='sequential', report=None):
        return ops.import_animations(entries, rigs, mode=mode, report=report)
