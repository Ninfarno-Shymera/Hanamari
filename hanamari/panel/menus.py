from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import QMenuBar

from hanamari.panel.words import SETTINGS

SHOWN = "editor/showMenus"

STYLE = """
QMenuBar { background: transparent; color: #dfe8f0; font-size: 13px; }
QMenuBar::item { padding: 4px 10px; border-radius: 6px; }
QMenuBar::item:selected { background: #34404f; }
QMenu { background: #1d2530; color: #dfe8f0; border: 1px solid #34404f; padding: 6px; font-size: 13px; }
QMenu::item { padding: 6px 24px; border-radius: 6px; }
QMenu::item:selected { background: #2c5475; }
QMenu::separator { height: 1px; background: #34404f; margin: 6px; }
"""


class Menus(QMenuBar):
    """The menus of the editor. Their shortcuts also work while they are hidden."""

    def __init__(self, window):
        super().__init__(window)
        self.setStyleSheet(STYLE)
        self.setVisible(SETTINGS.value(SHOWN, True, type=bool))

    def add(self, name: str, options: list) -> None:
        """Each option is (text, shortcut, what it does). None is a line."""
        menu = self.addMenu(name)
        for option in options:
            if option is None:
                menu.addSeparator()
                continue
            text, shortcut, run = option
            action = QAction(text, self)
            action.setShortcut(QKeySequence(shortcut))
            action.triggered.connect(lambda checked, run=run: run())
            menu.addAction(action)
            self.parentWidget().addAction(action)        # the window keeps the shortcut alive

    def toggle(self) -> None:
        """Hide or show them, and remember it."""
        self.setVisible(self.isHidden())
        SETTINGS.setValue(SHOWN, not self.isHidden())