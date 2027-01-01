from PyQt6.QtCore import QSettings, Qt, pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QGridLayout, QLabel

from hanamari.panel.panels import MARGIN, Panel

SETTINGS = QSettings("Hanamari", "Hanamari")     # Windows keeps it. Never put text here
ALWAYS = "editor/showWords"
LABELS = ("Words", "Characters", "Characters without spaces")

def alwaysShown() -> bool:
    """Whether the words are also shown while typing."""
    return SETTINGS.value(ALWAYS, False, type=bool)


def amount(total: int, selected: int) -> str:
    return f"{selected:,} of {total:,}" if selected else f"{total:,}"


class WordCount(Panel):
    """A small window with the numbers of the document. It does not block the editor."""

    alwaysChanged = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QGridLayout(self)
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        layout.setHorizontalSpacing(60)
        layout.setVerticalSpacing(12)
        self.numbers = []
        for row, text in enumerate(LABELS):
            number = QLabel("0")
            layout.addWidget(QLabel(text), row, 0)
            layout.addWidget(number, row, 1, Qt.AlignmentFlag.AlignRight)
            self.numbers.append(number)

        self.always = QCheckBox("Show word count while typing")
        self.always.toggled.connect(self._remember)
        layout.addWidget(self.always, len(LABELS), 0, 1, 2)      # it takes both columns

    def reveal(self) -> None:
        self.always.setChecked(alwaysShown())
        super().reveal()

    def setNumbers(self, total: list, selected: list) -> None:
        for number, whole, part in zip(self.numbers, total, selected):
            number.setText(amount(whole, part))
    
    def _remember(self, always: bool) -> None:
        SETTINGS.setValue(ALWAYS, always)
        self.alwaysChanged.emit(always)