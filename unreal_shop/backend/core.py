"""Runtime-independent interface and shared operation results."""
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from time import perf_counter
from typing import Literal

from unreal_shop.ui.catalog import RigEntry, AnimationEntry

Entry = RigEntry | AnimationEntry
Status = Literal['ok', 'skipped', 'failed']


@dataclass
class Result:
    name: str
    status: Status
    message: str = ''


def attempt(name: str, fn: Callable[[], Result]) -> Result:
    try:
        return fn()
    except Exception as exc:
        return Result(name, 'failed', str(exc))


class ImporterBackend(ABC):
    is_mock = False

    @abstractmethod
    def asset_exists(self, path: str) -> bool: ...

    @abstractmethod
    def load_rig(self, entry: RigEntry) -> Result: ...

    @abstractmethod
    def load_animation(self, entry: AnimationEntry, rigs: dict[str, RigEntry]) -> Result: ...

    @abstractmethod
    def sync(self, entry: Entry) -> None: ...

    def import_animations(self, entries: Iterable[AnimationEntry], rigs: dict[str, RigEntry], *, mode='sequential', report=None):
        if mode not in ('sequential', 'batch'):
            raise ValueError(f'Unknown mode: {mode}')
        start = perf_counter()
        results = []
        for entry in entries:
            result = attempt(entry.name, lambda: self.load_animation(entry, rigs))
            results.append(result)
            if report:
                report(result)
        return results, perf_counter() - start

    def import_character_animations(self, character, entries, rigs, *, mode='sequential', include_rig=False, report=None):
        if mode not in ('sequential', 'batch'):
            raise ValueError(f'Unknown mode: {mode}')
        start = perf_counter()
        results = []
        if include_rig:
            result = attempt(character, lambda: self.load_rig(rigs[character]))
            results.append(result)
            if report:
                report(result)
            if result.status != 'ok':
                return results, perf_counter() - start
        animations, _ = self.import_animations(
            (a for a in entries if a.character == character), rigs,
            mode=mode, report=report,
        )
        return results + animations, perf_counter() - start
