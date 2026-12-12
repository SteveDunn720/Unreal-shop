"""Modeless PySide6 browser for Unreal-shop."""
from pathlib import Path
import unreal
from PySide6 import QtCore, QtGui, QtWidgets
from unreal_shop.asset.core import asset_exists
from .catalog import RIGS, ANIMATIONS
from . import operations as ops
from .style import apply_dark_style
from .thumbnail import ThumbnailClient

_app = None
_window = None
_tick = None
_pumping = False


class Browser(QtWidgets.QDialog):
    def __init__(self, rigs=RIGS, animations=ANIMATIONS, *, live_thumbnails=False):
        super().__init__()
        self.rigs = {r.name: r for r in rigs}
        self.animations = tuple(animations)
        self.busy = False
        apply_dark_style(self)
        self.thumbnails = ThumbnailClient(self) if live_thumbnails else None
        self.setWindowTitle('Unreal-shop | Production Importer')
        self.resize(1040, 690)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QtWidgets.QVBoxLayout(self)
        title = QtWidgets.QLabel('Production Importer')
        title.setStyleSheet('font-size: 22px; font-weight: 600;')
        layout.addWidget(title)
        toolbar = QtWidgets.QHBoxLayout()
        self.character = QtWidgets.QComboBox()
        self.character.addItems(self.rigs)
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
        self.cards.setIconSize(QtCore.QSize(128, 128))
        self.cards.setGridSize(QtCore.QSize(150, 174))
        self.cards.itemClicked.connect(self.rig_clicked)
        ll.addWidget(self.cards)
        splitter.addWidget(left)
        right = QtWidgets.QWidget()
        rl = QtWidgets.QVBoxLayout(right)
        rl.addWidget(QtWidgets.QLabel('ANIMATIONS BY SEQUENCE'))
        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(['Sequence / Animation', 'Character', 'In project'])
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

    def refresh(self, *_):
        if self.busy:
            return
        self.cards.clear()
        for rig in self.rigs.values():
            present = asset_exists(rig.asset_path)
            item = QtWidgets.QListWidgetItem(self.icon(rig, present), f'{rig.name}\n{"Imported" if present else "Not imported"}')
            item.setData(QtCore.Qt.ItemDataRole.UserRole, rig.name)
            item.setToolTip(rig.asset_path)
            self.cards.addItem(item)
            if rig.name == self.character.currentText():
                item.setSelected(True)
        self.tree.clear()
        groups = {}
        for i, anim in enumerate(self.animations):
            if self.sequence.currentIndex() and anim.sequence != self.sequence.currentText():
                continue
            if self.filter_character.isChecked() and anim.character != self.character.currentText():
                continue
            if anim.sequence not in groups:
                groups[anim.sequence] = QtWidgets.QTreeWidgetItem(self.tree, [anim.sequence])
            item = QtWidgets.QTreeWidgetItem(groups[anim.sequence], [anim.name, anim.character, 'Imported' if asset_exists(anim.asset_path) else 'Missing'])
            item.setData(0, QtCore.Qt.ItemDataRole.UserRole, i)
            item.setToolTip(0, anim.asset_path)
        self.tree.expandAll()

    def rig_clicked(self, item):
        name = item.data(QtCore.Qt.ItemDataRole.UserRole)
        self.character.setCurrentText(name)
        entry = self.rigs[name]
        self.popup(entry, lambda: ops.load_rig(entry))

    def animation_clicked(self, item, _column):
        index = item.data(0, QtCore.Qt.ItemDataRole.UserRole)
        if index is not None:
            entry = self.animations[index]
            self.popup(entry, lambda: ops.load_animation(entry, self.rigs))

    def popup(self, entry, action):
        if self.busy:
            return
        present = asset_exists(entry.asset_path)
        menu = QtWidgets.QMenu(self)
        run = menu.addAction('Reimport' if present else 'Import')
        run.setEnabled(entry.source is not None)
        run.triggered.connect(lambda: self.run_one(entry.name, action))
        browse = menu.addAction('Show in Content Browser')
        browse.setEnabled(present)
        browse.triggered.connect(lambda: ops.sync(entry))
        menu.addSeparator()
        info = menu.addAction(str(entry.source or 'No source configured'))
        info.setEnabled(False)
        menu.aboutToHide.connect(menu.deleteLater)
        menu.popup(QtGui.QCursor.pos())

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
        self.execute(lambda: self.report(ops.attempt(name, action)))

    def run_batch(self, include_rig):
        name = self.character.currentText()
        if not name:
            return
        # Always all catalog animations for character, regardless of UI filters.
        def run():
            results, elapsed = ops.import_character_animations(name, self.animations, self.rigs,
                mode=self.mode.currentText(), include_rig=include_rig, report=self.report)
            self.log.appendPlainText(f'Finished in {elapsed:.2f}s | ' + ' | '.join(f'{s}: {sum(r.status == s for r in results)}' for s in ('ok','skipped','failed')))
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
    global _window, _tick
    if _tick is not None:
        unreal.unregister_slate_post_tick_callback(_tick)
        _tick = None
    _window = None


def show(*, live_thumbnails=False):
    global _app, _window, _tick
    if _window is not None:
        _window.show()
        _window.raise_()
        _window.activateWindow()
        return _window
    _app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    _window = Browser(live_thumbnails=live_thumbnails)
    _window.destroyed.connect(_cleanup)
    _window.show()
    unreal.parent_external_window_to_slate(int(_window.winId()))
    _tick = unreal.register_slate_post_tick_callback(_pump)
    return _window
