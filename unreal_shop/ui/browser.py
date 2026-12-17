"""Modeless PySide6 browser for Unreal-shop."""

from __future__ import annotations
from pathlib import Path
from PySide6 import QtCore, QtGui, QtWidgets
from unreal_shop.backend import editor_module, get_backend
from unreal_shop.backend.core import Result, attempt
from .catalog import RIGS, ANIMATIONS, AnimationEntry, RigEntry
from .style import apply_dark_style
from .thumbnail import ThumbnailClient

_app = None
_window = None
_tick = None
_pumping = False
_editor = None


class Browser(QtWidgets.QDialog):
    def __init__(self, rigs=None, animations=None, *, backend=None, live_thumbnails=False):
        super().__init__()
        self.backend = get_backend() if backend is None else backend
        self.rigs = {r.name: r for r in (RIGS if rigs is None else rigs)}
        self.animations = tuple(ANIMATIONS if animations is None else animations)
        self.busy = False
        apply_dark_style(self)
        self.thumbnails = ThumbnailClient(self) if live_thumbnails and not self.backend.is_mock else None
        self.setWindowTitle('Unreal-shop | Production Importer' + (' [MOCK]' if self.backend.is_mock else ''))
        self.resize(1040, 690)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QtWidgets.QVBoxLayout(self)
        title = QtWidgets.QLabel('Production Importer')
        title.setStyleSheet('font-size: 22px; font-weight: 600;')
        layout.addWidget(title)
        toolbar = QtWidgets.QHBoxLayout()
        self.character = QtWidgets.QComboBox()
        for rig in self.rigs.values():
            self.character.addItem(rig.label, rig.name)
        self.sequence = QtWidgets.QComboBox()
        self.sequence.addItems(['All sequences', *sorted({a.sequence for a in self.animations})])
        self.filter_character = QtWidgets.QCheckBox('Selected character only')
        self.mode = QtWidgets.QComboBox()
        self.mode.addItems(['sequential', 'batch'])
        refresh = QtWidgets.QPushButton('Refresh')
        refresh.clicked.connect(self.refresh_thumbnails)
        for label, widget in [('Character', self.character), ('Sequence', self.sequence), ('Mode', self.mode)]:
            toolbar.addWidget(QtWidgets.QLabel(label))
            toolbar.addWidget(widget)
        toolbar.addWidget(self.filter_character)
        toolbar.addStretch()
        toolbar.addWidget(refresh)
        layout.addLayout(toolbar)
        splitter = QtWidgets.QSplitter()
        layout.addWidget(splitter, 1)
        left = QtWidgets.QWidget()
        ll = QtWidgets.QVBoxLayout(left)
        ll.addWidget(QtWidgets.QLabel('CHARACTERS'))
        self.cards = QtWidgets.QListWidget()
        self.cards.setViewMode(QtWidgets.QListView.ViewMode.IconMode)
        self.cards.setResizeMode(QtWidgets.QListView.ResizeMode.Adjust)
        self.cards.setMovement(QtWidgets.QListView.Movement.Static)
        self.cards.setIconSize(QtCore.QSize(64, 64))
        self.cards.setGridSize(QtCore.QSize(100, 110))
        self.cards.itemClicked.connect(self.rig_clicked)
        ll.addWidget(self.cards)
        splitter.addWidget(left)
        right = QtWidgets.QWidget()
        rl = QtWidgets.QVBoxLayout(right)
        rl.addWidget(QtWidgets.QLabel('ANIMATIONS BY SEQUENCE'))
        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(
            ["Sequence / Shot / Animation", "Character", "In project"]
        )
        self.tree.header().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.tree.itemClicked.connect(self.animation_clicked)
        rl.addWidget(self.tree)
        splitter.addWidget(right)
        splitter.setSizes([330, 700])
        buttons = QtWidgets.QHBoxLayout()
        self.batch_anim = QtWidgets.QPushButton('Import / reimport all character animations')
        self.batch_rig = QtWidgets.QPushButton('Reimport character + all animations')
        self.batch_anim.clicked.connect(lambda: self.run_batch(False))
        self.batch_rig.clicked.connect(lambda: self.run_batch(True))
        buttons.addWidget(self.batch_anim)
        buttons.addWidget(self.batch_rig)
        layout.addLayout(buttons)
        self.log = QtWidgets.QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(130)
        layout.addWidget(self.log)
        self.sequence.currentIndexChanged.connect(self.refresh)
        self.character.currentIndexChanged.connect(self.refresh)
        self.filter_character.toggled.connect(self.refresh)
        if self.thumbnails is not None:
            self.thumbnails.ready.connect(self.thumbnail_ready)
            self.thumbnails.failed.connect(self.thumbnail_failed)
        self.refresh()

    def refresh_thumbnails(self):
        if self.thumbnails is not None:
            self.thumbnails.clear()
        self.refresh()

    def thumbnail_ready(self, path, icon):
        for index in range(self.cards.count()):
            item = self.cards.item(index)
            if item.toolTip() == path:
                item.setIcon(icon)

    def thumbnail_failed(self, path, error):
        self.log.appendPlainText(f"[THUMBNAIL] {path}: {error}")

    def icon(self, entry, present):
        if present and entry.thumbnail and Path(entry.thumbnail).is_file():
            return QtGui.QIcon(str(entry.thumbnail))
        if present and self.thumbnails is not None:
            icon = self.thumbnails.request(entry.asset_path)
            if icon is not None:
                return icon
        pix = QtGui.QPixmap(128, 128)
        pix.fill(QtGui.QColor('#333b45' if present else '#25282d'))
        if present:
            painter = QtGui.QPainter(pix)
            painter.setPen(QtGui.QColor('#c1d7ee'))
            painter.drawText(pix.rect(), QtCore.Qt.AlignmentFlag.AlignCenter, 'SK')
            painter.end()
        return QtGui.QIcon(pix)
    
    def update_group_status(self, item) -> tuple[int, int]:
        """Recursively count imported and available animations."""

        data = item.data(
            0,
            QtCore.Qt.ItemDataRole.UserRole,
        )

        if data is not None and data[0] == "animation":
            entry = self.animations[data[1]]

            imported = int(
                self.backend.asset_exists(entry.asset_path)
            )

            return imported, 1

        imported = 0
        total = 0

        for index in range(item.childCount()):
            child = item.child(index)

            child_imported, child_total = (
                self.update_group_status(child)
            )

            imported += child_imported
            total += child_total

        if total:
            item.setText(
                2,
                f"{imported}/{total} imported",
            )

        return imported, total

    def refresh(self, *_):
        if self.busy:
            return
        self.cards.clear()
        for rig in self.rigs.values():
            present = self.backend.asset_exists(rig.asset_path)
            item = QtWidgets.QListWidgetItem(self.icon(rig, present), f'{rig.label}\n{"Imported" if present else "Not imported"}')
            item.setData(QtCore.Qt.ItemDataRole.UserRole, rig.name)
            item.setToolTip(rig.asset_path)
            self.cards.addItem(item)
            if rig.name == self.character.currentData():
                item.setSelected(True)
        self.tree.clear()

        sequence_groups = {}
        shot_groups = {}
        subshot_groups = {}

        role = QtCore.Qt.ItemDataRole.UserRole

        for index, anim in enumerate(self.animations):

            if (
                self.sequence.currentIndex()
                and anim.sequence != self.sequence.currentText()
            ):
                continue

            if (
                self.filter_character.isChecked()
                and anim.character != self.character.currentData()
            ):
                continue

            # Production sequence.
            if anim.sequence not in sequence_groups:
                item = QtWidgets.QTreeWidgetItem(
                    self.tree,
                    [anim.sequence],
                )

                item.setData(
                    0,
                    role,
                    ("sequence", anim.sequence),
                )

                sequence_groups[anim.sequence] = item

            sequence_item = sequence_groups[anim.sequence]

            # Production shot.
            shot_key = (
                anim.sequence,
                anim.shot_name,
            )

            if shot_key not in shot_groups:
                item = QtWidgets.QTreeWidgetItem(
                    sequence_item,
                    [anim.shot_name],
                )

                item.setData(
                    0,
                    role,
                    ("shot", shot_key),
                )

                shot_groups[shot_key] = item

            shot_item = shot_groups[shot_key]

            # Full animation or subshot.
            subshot_key = (
                anim.sequence,
                anim.shot_name,
                anim.subshot,
            )

            if subshot_key not in subshot_groups:
                item = QtWidgets.QTreeWidgetItem(
                    shot_item,
                    [anim.subshot or "Full animation"],
                )

                item.setData(
                    0,
                    role,
                    ("subshot", subshot_key),
                )

                subshot_groups[subshot_key] = item

            subshot_item = subshot_groups[subshot_key]

            # Individual animation.
            rig = self.rigs.get(anim.character)

            character_label = (
                rig.label if rig else anim.character
            )

            if anim.instance:
                character_label += f" ({anim.instance})"

            present = self.backend.asset_exists(
                anim.asset_path
            )

            item = QtWidgets.QTreeWidgetItem(
                subshot_item,
                [
                    anim.name,
                    character_label,
                    "Imported" if present else "Missing",
                ],
            )

            item.setData(
                0,
                role,
                ("animation", index),
            )

            item.setToolTip(
                0,
                anim.asset_path,
            )

        self.update_group_status(self.tree.invisibleRootItem())

        self.tree.expandAll()

    def rig_clicked(self, item):
        name = item.data(QtCore.Qt.ItemDataRole.UserRole)
        self.character.setCurrentIndex(self.character.findData(name))
        entry = self.rigs[name]
        self.popup(entry, lambda: self.backend.load_rig(entry))

    def animation_clicked(self, item, _column):
        data = item.data(
            0,
            QtCore.Qt.ItemDataRole.UserRole,
        )

        if data is None:
            return

        kind, value = data

        # Individual animation.
        if kind == "animation":
            entry = self.animations[value]

            self.popup(
                entry,
                lambda: self.backend.load_animation(
                    entry,
                    self.rigs,
                ),
            )

            return

        # Production sequence.
        if kind == "sequence":
            entries = [
                entry
                for entry in self.animations
                if entry.sequence == value
            ]

            name = value

        # Production shot.
        elif kind == "shot":
            sequence, shot = value

            entries = [
                entry
                for entry in self.animations
                if entry.sequence == sequence
                and entry.shot_name == shot
            ]

            name = shot

        # Full animation or subshot.
        elif kind == "subshot":
            sequence, shot, subshot = value

            entries = [
                entry
                for entry in self.animations
                if entry.sequence == sequence
                and entry.shot_name == shot
                and entry.subshot == subshot
            ]

            name = f"{shot} / {subshot or 'Full animation'}"

        else:
            return

        self.group_popup(name, entries)

    def popup(self, entry, action):
        if self.busy:
            return
        present = self.backend.asset_exists(entry.asset_path)
        menu = QtWidgets.QMenu(self)
        run = menu.addAction('Reimport' if present else 'Import')
        run.setEnabled(entry.source is not None)
        run.triggered.connect(lambda: self.run_one(entry.name, action))
        browse = menu.addAction('Show in Content Browser')
        browse.setEnabled(present)
        browse.triggered.connect(lambda: self.navigate(entry))
        menu.addSeparator()
        info = menu.addAction(str(entry.source or 'No source configured'))
        info.setEnabled(False)
        menu.aboutToHide.connect(menu.deleteLater)
        menu.popup(QtGui.QCursor.pos())
    
    def group_popup(
        self,
        name: str,
        entries: list[AnimationEntry],
    ):
        """Show import options for a group of animations."""

        if self.busy or not entries:
            return

        menu = QtWidgets.QMenu(self)

        characters = {
            entry.character
            for entry in entries
        }

        missing_rigs = [
            self.rigs[character]
            for character in sorted(characters)
            if not self.backend.asset_exists(
                self.rigs[character].asset_path
            )
        ]

        info = menu.addAction(name)
        info.setEnabled(False)

        info = menu.addAction(
            f"{len(entries)} animations | "
            f"{len(characters)} characters"
        )
        info.setEnabled(False)

        menu.addSeparator()

        action = menu.addAction(
            f"Import / reimport {len(entries)} animations"
        )

        action.setEnabled(not missing_rigs)

        action.triggered.connect(
            lambda: self.run_animation_group(
                name,
                entries,
            )
        )

        if missing_rigs:
            action = menu.addAction(
                f"Import {len(missing_rigs)} missing rigs "
                f"+ {len(entries)} animations"
            )

            action.triggered.connect(
                lambda: self.run_animation_group(
                    name,
                    entries,
                    include_missing_rigs=True,
                )
            )

            menu.addSeparator()

            for rig in missing_rigs:
                info = menu.addAction(
                    f"Missing rig: {rig.label}"
                )
                info.setEnabled(False)

        menu.aboutToHide.connect(menu.deleteLater)

        menu.popup(QtGui.QCursor.pos())

    def navigate(self, entry):
        try:
            self.backend.sync(entry)
            if self.backend.is_mock:
                self.log.appendPlainText(f'[MOCK] Navigate: {entry.asset_path}')
        except Exception as exc:
            self.log.appendPlainText(f'[FAILED] {exc}')

    def report(self, result):
        self.log.appendPlainText(f'[{result.status.upper()}] {result.name}: {result.message}')
        self.log.repaint()

    def execute(self, action):
        if self.busy:
            return
        self.busy = True
        self.setEnabled(False)
        try:
            action()
        except Exception as exc:
            self.log.appendPlainText(f'[FAILED] {exc}')
        finally:
            self.busy = False
            self.setEnabled(True)
            self.refresh_thumbnails()

    def run_one(self, name, action):
        self.execute(lambda: self.report(attempt(name, action)))

    def run_batch(self, include_rig):
        name = self.character.currentData()
        if not name:
            return
        # Always all catalog animations for character, regardless of UI filters.
        def run():
            results, elapsed = self.backend.import_character_animations(name, self.animations, self.rigs,
                mode=self.mode.currentText(), include_rig=include_rig, report=self.report)
            self.log.appendPlainText(f'Finished in {elapsed:.2f}s | ' + ' | '.join(f'{s}: {sum(r.status == s for r in results)}' for s in ('ok','skipped','failed')))
        self.execute(run)
    
    def run_animation_group(
        self,
        name: str,
        entries: list[AnimationEntry],
        *,
        include_missing_rigs: bool = False,
    ):
        """Import animations belonging to a production group."""

        def run():
            failed_characters = set()

            if include_missing_rigs:
                characters = sorted({
                    entry.character
                    for entry in entries
                })

                for character in characters:
                    rig = self.rigs[character]

                    if self.backend.asset_exists(rig.asset_path):
                        continue

                    result = attempt(
                        rig.name,
                        lambda: self.backend.load_rig(rig),
                    )

                    self.report(result)

                    if not self.backend.asset_exists(
                        rig.asset_path
                    ):
                        failed_characters.add(character)

            valid_entries = []

            for entry in entries:
                rig = self.rigs[entry.character]

                if (
                    entry.character in failed_characters
                    or not self.backend.asset_exists(rig.asset_path)
                ):
                    self.report(
                        Result(
                            entry.name,
                            "skipped",
                            f"Required rig is missing: {rig.name}",
                        )
                    )
                    continue

                valid_entries.append(entry)

            if not valid_entries:
                return

            results, elapsed = self.backend.import_animations(
                valid_entries,
                self.rigs,
                mode=self.mode.currentText(),
                report=self.report,
            )

        self.execute(run)

    def closeEvent(self, event):
        if self.busy:
            event.ignore()
        else:
            super().closeEvent(event)
            


def _pump(_delta):
    global _pumping
    if _pumping:
        return
    _pumping = True
    try:
        _app.processEvents()
    finally:
        _pumping = False


def _cleanup(*_):
    global _window, _tick, _editor
    if _tick is not None and _editor is not None:
        _editor.unregister_slate_post_tick_callback(_tick)
    _tick = None
    _editor = None
    _window = None


def show(*, rigs=None, animations=None, backend=None, live_thumbnails=False):
    """Show a modeless window; outside Unreal the caller owns app.exec()."""
    global _app, _window, _tick, _editor
    if _window is not None:
        if rigs is not None or animations is not None or backend is not None:
            raise RuntimeError('Close the current importer before changing its catalog or backend.')
        _window.show()
        _window.raise_()
        _window.activateWindow()
        return _window
    _editor = editor_module()
    _app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    _window = Browser(rigs, animations, backend=backend, live_thumbnails=live_thumbnails)
    _window.destroyed.connect(_cleanup)
    _window.show()
    if _editor is not None:
        _editor.parent_external_window_to_slate(int(_window.winId()))
        _tick = _editor.register_slate_post_tick_callback(_pump)
    return _window
