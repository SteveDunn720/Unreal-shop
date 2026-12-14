"""In-memory simulation; never imports Unreal or writes production files."""
from collections.abc import Iterable
from time import sleep

from .core import ImporterBackend, Result, Entry
from unreal_shop.ui.catalog import RigEntry, AnimationEntry


class MockBackend(ImporterBackend):
    is_mock = True

    def __init__(self, imported_paths: Iterable[str] = (), *, validate_sources=False, delay=0.0, fail_paths: Iterable[str] = ()):
        self.imported_paths = set(imported_paths)
        self.validate_sources = validate_sources
        self.delay = delay
        self.fail_paths = set(fail_paths)

    def asset_exists(self, path: str) -> bool:
        return path in self.imported_paths

    def _missing(self, entry: Entry) -> bool:
        return entry.source is None or (self.validate_sources and not entry.source.is_file())

    def _load(self, entry: Entry) -> Result:
        if self._missing(entry):
            return Result(entry.name, 'skipped', 'No published FBX')
        if entry.asset_path in self.fail_paths:
            raise RuntimeError('Simulated import failure')
        action = 'REIMPORT' if self.asset_exists(entry.asset_path) else 'IMPORT'
        message = f'[MOCK] {action}: {entry.source} -> {entry.asset_path}'
        print(message)
        if self.delay > 0:
            sleep(self.delay)
        self.imported_paths.add(entry.asset_path)
        return Result(entry.name, 'ok', message)

    def load_rig(self, entry: RigEntry) -> Result:
        return self._load(entry)

    def load_animation(self, entry: AnimationEntry, rigs: dict[str, RigEntry]) -> Result:
        if self._missing(entry):
            return Result(entry.name, 'skipped', 'No published FBX')
        rig = rigs[entry.character]
        if not self.asset_exists(rig.asset_path):
            raise RuntimeError(f'Rig is not imported: {rig.name}')
        return self._load(entry)

    def sync(self, entry: Entry) -> None:
        if not self.asset_exists(entry.asset_path):
            raise RuntimeError(f'Asset not imported: {entry.asset_path}')
        print(f'[MOCK] Navigate: {entry.asset_path}')

    def import_animations(self, entries, rigs, *, mode='sequential', report=None):
        print(f'[MOCK] {mode} animation import (simulated, not a performance benchmark)')
        return super().import_animations(entries, rigs, mode=mode, report=report)
