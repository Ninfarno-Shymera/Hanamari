from PyQt6.QtCore import QSettings, Qt, pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QDialog, QGridLayout, QLabel
from PyQt6.QtGui import QColor, QPainter

SETTINGS = QSettings("Hanamari", "Hanamari")     # Windows keeps it. Never put text here
ALWAYS = "editor/showWords"
LABELS = ("Words", "Characters", "Characters without spaces")
MARGIN = 20
BACKGROUND = QColor("#1d2530")
BORDER = QColor("#34404f")
RADIUS = 10

STYLE = """
WordCount { background: #1d2530; }
QLabel, QCheckBox { color: #dfe8f0; font-size: 13px; }
"""


def alwaysShown() -> bool:
    """Whether the words are also shown while typing."""
    return SETTINGS.value(ALWAYS, False, type=bool)


def amount(total: int, selected: int) -> str:
    return f"{selected:,} of {total:,}" if selected else f"{total:,}"


class WordCount(QDialog):
    """A small window with the numbers of the document. It does not block the editor."""

    alwaysChanged = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)      # for the round corners
        self.setStyleSheet(STYLE)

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
        """Show the panel in the middle of the editor."""
        self.always.setChecked(alwaysShown())
        self.adjustSize()
        editor = self.parentWidget()
        self.move(editor.mapToGlobal(editor.rect().center()) - self.rect().center())
        self.show()

    def setNumbers(self, total: list, selected: list) -> None:
        for number, whole, part in zip(self.numbers, total, selected):
            number.setText(amount(whole, part))
    
    def paintEvent(self, event) -> None:
        """The window is transparent: only this rounded panel is seen."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(BORDER)
        painter.setBrush(BACKGROUND)
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), RADIUS, RADIUS)

    def _remember(self, always: bool) -> None:
        SETTINGS.setValue(ALWAYS, always)
        self.alwaysChanged.emit(always)