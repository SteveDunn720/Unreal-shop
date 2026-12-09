import json
import logging
from pathlib import Path
from typing import Any

from .core import confirm_overwrite, validate_file

log = logging.getLogger(__name__)


def _json_default(obj: Any) -> Any:
    """Convert additional Python types into JSON-compatible values."""
    if isinstance(obj, Path):
        return obj.as_posix()

    raise TypeError(
        f"Object of type {type(obj).__name__} "
        "is not JSON serializable."
    )


def loads_json(data: str | bytes) -> Any:
    """Decode a JSON string or bytes."""
    return json.loads(data)


def dumps_json(
    obj: Any,
    pretty: bool = False,
    compact: bool = False,
) -> str:
    """Encode an object as a JSON string."""
    return json.dumps(
        obj,
        indent=2 if pretty else None,
        separators=(",", ":") if compact and not pretty else None,
        ensure_ascii=False,
        default=_json_default,
    )


def load_json(filepath: Path) -> Any:
    """Load and decode a JSON file."""
    filepath = validate_file(filepath)

    data = loads_json(filepath.read_bytes())

    log.info(f"Loaded JSON file from {filepath}")

    return data


def export_json(
    filepath: Path,
    obj: Any,
    pretty: bool = True,
    compact: bool = False,
    *,
    force: bool = False,
) -> bool:
    """Encode an object as JSON and write it to a file."""
    filepath = Path(filepath)

    if not confirm_overwrite(filepath, force):
        return False

    data = dumps_json(
        obj,
        pretty=pretty,
        compact=compact,
    )

    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(data, encoding="utf-8")

    log.info(f"Exported JSON file to {filepath}")

    return True