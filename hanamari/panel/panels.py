from PyQt6.QtCore import QEvent, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

MARGIN = 20
BACKGROUND = QColor("#1d2530")
BORDER = QColor("#34404f")
RADIUS = 10
TITLE_WIDTH = 320

STYLE = """
QLabel, QCheckBox { color: #dfe8f0; font-size: 13px; }
QLineEdit { background: #000000; color: #dfe8f0; border: 1px solid #34404f; border-radius: 6px; padding: 6px 8px; font-size: 14px; font-weight: normal; }
QLineEdit:focus { border-color: #70a3cd; }
QPushButton { background: transparent; color: #dfe8f0; border: none; border-radius: 6px; padding: 6px 14px; font-size: 13px; }
QPushButton:hover { background: #34404f; }
QPushButton:default { background: #2c5475; }
"""


class Panel(QDialog):
    """A small rounded panel in the middle of a window, without a border."""

    def __init__(self, parent, kind=Qt.WindowType.Popup):
        super().__init__(parent)
        self.setWindowFlags(kind | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)      # for the round corners
        self.setStyleSheet(STYLE)

    def reveal(self) -> None:
        """Show the panel in the middle of its window."""
        self.adjustSize()
        window = self.parentWidget()
        self.move(window.mapToGlobal(window.rect().center()) - self.rect().center())
        self.show()

    def paintEvent(self, event) -> None:
        """The window is transparent: only this rounded panel is seen."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(BORDER)
        painter.setBrush(BACKGROUND)
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), RADIUS, RADIUS)


class TitlePanel(Panel):
    """Asks for a title. Esc, or a click outside, cancels it."""

    chosen = pyqtSignal(str)

    def __init__(self, parent, text: str, button: str):
        super().__init__(parent, Qt.WindowType.Dialog)       # a real window: it can be typed in
        self.title = QLineEdit()
        self.title.setMinimumWidth(TITLE_WIDTH)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        create = QPushButton(button)
        create.setDefault(True)              # Enter presses it
        create.clicked.connect(self._choose)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(create)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        layout.setSpacing(12)
        layout.addWidget(QLabel(text))
        layout.addWidget(self.title)
        layout.addLayout(buttons)

    def ask(self, title: str) -> None:
        """Show the panel with a suggested title."""
        self.title.setText(title)
        self.title.selectAll()
        self.title.setFocus()
        self.reveal()
        self.activateWindow()

    def event(self, event) -> bool:
        if event.type() == QEvent.Type.WindowDeactivate:
            self.reject()
        return super().event(event)

    def _choose(self) -> None:
        self.accept()
        self.chosen.emit(self.title.text())