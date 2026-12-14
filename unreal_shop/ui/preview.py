"""Run the production browser as a standalone Qt application."""
import argparse
import sys

from unreal_shop.backend.mock import MockBackend
from .catalog import RIGS, ANIMATIONS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validate-sources', action='store_true')
    parser.add_argument('--empty', action='store_true', help='Start with no simulated imported assets')
    args = parser.parse_args()
    from PySide6.QtWidgets import QApplication
    from .browser import show
    app = QApplication.instance() or QApplication(sys.argv[:1])
    backend = MockBackend(
        imported_paths=() if args.empty else [RIGS[0].asset_path],
        validate_sources=args.validate_sources,
    )
    window = show(rigs=RIGS, animations=ANIMATIONS, backend=backend)
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
