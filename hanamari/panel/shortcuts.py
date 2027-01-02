from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel

from hanamari.panel.panels import MARGIN, Panel

TEXT = [
    ("Bold", "Ctrl+B"), ("Italic", "Ctrl+I"), ("Underline", "Ctrl+U"), ("Strikethrough", "Ctrl+Shift+S"),
    ("Align left", "Ctrl+Shift+L"), ("Center", "Ctrl+Shift+E"), ("Justify", "Ctrl+Shift+J"),
    ("Indent", "Tab"), ("Remove indent", "Shift+Tab"), ("New line, same paragraph", "Shift+Enter"),
    ("Undo", "Ctrl+Z"), ("Redo", "Ctrl+Y"), ("Paste without format", "Ctrl+Shift+V"),
]
WRITING = [
    ("Title 1, 2 or 3", "#  ##  ###  + space"), ("Bulleted list", "-  + space"), ("Numbered list", "1.  + space"),
    ("Quote", ">  + space"), ("Link", "[text](address)"), ("Open a link", "Ctrl+click"),
]
FIND = [
    ("Next, previous", "Enter, Shift+Enter"), ("Replace one, in its box", "Enter"),
    ("Replace all, in its box", "Ctrl+Enter"), ("Close", "Esc"),
]


class ShortcutsPanel(Panel):
    """Every shortcut of the editor. Those of the menus are read from the menus."""

    def __init__(self, parent):
        super().__init__(parent)
        menus = [(action.text(), action.shortcut().toString()) for action in parent.actions() if not action.shortcut().isEmpty()]
        columns = QHBoxLayout(self)
        columns.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        columns.setSpacing(50)
        for sections in ({"Menus": menus, "Find and replace": FIND}, {"Text": TEXT, "While writing": WRITING}):
            columns.addLayout(self._buildColumn(sections))

    def _buildColumn(self, sections: dict) -> QGridLayout:
        column = QGridLayout()
        column.setHorizontalSpacing(30)
        column.setVerticalSpacing(7)
        for name, shortcuts in sections.items():
            title = QLabel(name)
            title.setStyleSheet("color: #70a3cd; font-weight: bold; padding-top: 6px;")
            column.addWidget(title, column.rowCount(), 0)
            for text, keys in shortcuts:
                row = column.rowCount()
                column.addWidget(QLabel(text), row, 0)
                column.addWidget(QLabel(keys), row, 1, Qt.AlignmentFlag.AlignRight)
        column.setRowStretch(column.rowCount(), 1)       # the free space stays below
        return column