import logging
from collections.abc import Iterable
from pathlib import Path

log = logging.getLogger(__name__)


def validate_file(
    filepath: Path,
    *,
    extension: str | None = None,
) -> Path:
    """Validate that a file exists and has the expected extension."""
    filepath = Path(filepath)

    if not filepath.exists():
        raise FileNotFoundError(f"No file was found at {filepath}")

    if not filepath.is_file():
        raise IsADirectoryError(
            f"Found directory instead of file at {filepath}"
        )

    if extension:
        extension = "." + extension.lstrip(".").lower()

        if filepath.suffix.lower() != extension:
            raise ValueError(
                f"Expected a {extension} file at {filepath}"
            )

    return filepath


def confirm_overwrite(
    filepath: Path | Iterable[Path],
    force: bool = False,
) -> bool:
    """Confirm that existing files can be overwritten."""
    if isinstance(filepath, (str, Path)):
        resolved_paths = (Path(filepath),)
    else:
        resolved_paths = tuple(Path(p) for p in filepath)

    existing_paths: list[Path] = []

    for path in resolved_paths:
        if path.is_dir():
            raise IsADirectoryError(
                f"Found directory instead of file at {path}"
            )

        if path.exists():
            existing_paths.append(path)

    if force or not existing_paths:
        return True

    import unreal

    existing_paths_str = "\n".join(
        str(path) for path in existing_paths
    )

    confirm = unreal.EditorDialog.show_message(
        title="File Overwrite",
        message=(
            "The following files already exist and will be "
            "overwritten. Are you sure you want to continue?\n\n"
            f"{existing_paths_str}"
        ),
        message_type=unreal.AppMsgType.YES_NO,
        default_value=unreal.AppReturnType.NO,
    )

    return confirm == unreal.AppReturnType.YES


def prompt_user_for_directory(
    message: str = "Select Directory",
    directory: Path | None = None,
) -> Path | None:
    """Prompt the user to select a filesystem directory."""
    from PySide6 import QtWidgets

    if QtWidgets.QApplication.instance() is None:
        raise RuntimeError("No Qt application has been initialized.")

    result = QtWidgets.QFileDialog.getExistingDirectory(
        None,
        message,
        str(directory) if directory else "",
    )

    return Path(result) if result else None


def prompt_user_for_file(
    message: str = "Select File",
    directory: Path | None = None,
    file_filter: str = "All Files (*)",
) -> Path | None:
    """Prompt the user to select a filesystem file."""
    from PySide6 import QtWidgets

    if QtWidgets.QApplication.instance() is None:
        raise RuntimeError("No Qt application has been initialized.")

    result, _ = QtWidgets.QFileDialog.getOpenFileName(
        None,
        message,
        str(directory) if directory else "",
        file_filter,
    )

    return Path(result) if result else None