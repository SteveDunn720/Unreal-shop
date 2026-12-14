"""Local dark styling for Unreal-shop windows."""

DARK_STYLE = """
QWidget { background-color: #202124; color: #dedede; font-size: 12px; }
QToolTip { background: #303238; color: #eeeeee; border: 1px solid #54565a; }
QListWidget, QTreeWidget, QPlainTextEdit { background: #17181a; border: 1px solid #393b40; border-radius: 4px; }
QListWidget::item { border-radius: 5px; padding: 3px; }
QListWidget::item:selected, QTreeWidget::item:selected { background: #304e70; color: #ffffff; }
QListWidget::item:hover, QTreeWidget::item:hover { background: #343940; }
QHeaderView::section { background: #292b30; color: #d8d8d8; padding: 6px; border: 0; border-right: 1px solid #41434a; }
QPushButton, QComboBox { background: #303238; border: 1px solid #484b51; border-radius: 4px; padding: 5px 10px; }
QPushButton:hover, QComboBox:hover { background: #41454b; border-color: #688bb2; }
QPushButton:pressed { background: #304e70; }
QPushButton:disabled, QComboBox:disabled { color: #777; background: #252629; }
QComboBox QAbstractItemView { background: #292b30; selection-background-color: #304e70; }
QMenu { background: #292b30; border: 1px solid #484b51; padding: 4px; }
QMenu::item { padding: 6px 20px; }
QMenu::item:selected { background: #304e70; }
QMenu::item:disabled { color: #777; }
QSplitter::handle { background: #393b40; width: 3px; }
QScrollBar:vertical { background: #202124; width: 12px; }
QScrollBar::handle:vertical { background: #51545a; min-height: 24px; border-radius: 4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""


def apply_dark_style(widget):
    """Style this window only, without changing the shared Qt application."""
    widget.setStyleSheet(DARK_STYLE)
