from cryptography.exceptions import InvalidTag
from PyQt6.QtCore import QEventLoop, QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QMessageBox, QVBoxLayout, QWidget

from hanamari.panel.view import EditorView
from hanamari.panel.window import ICON
from hanamari.vault.library import Library
from hanamari.panel.words import WordCount, alwaysShown, amount

SIZE = (960, 700)
MARGIN = 24
SAVE_DELAY = 1000           # Pause without typing before saving (ms)
ERRORS = (InvalidTag, OSError, ValueError)      # What can fail with a document
LAST_KEYS = 150             # Wait before closing: the page sends the last keys (ms)

STYLE = """
Editor { background: #12161c; }
QLineEdit { background: transparent; color: #eeeeee; border: none; font-size: 22px; font-weight: bold; }
QLabel { color: #9a9aa5; font-size: 12px; }
"""

class Editor(QWidget):
    """The window of one document. It saves by itself."""

    saved = pyqtSignal()
    closed = pyqtSignal()

    def __init__(self, library: Library, path):
        super().__init__()
        self.library = library
        self.path = path
        self.pending = False                 # is there something to save?
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setStyleSheet(STYLE)
        self.setWindowIcon(QIcon(ICON))
        self.resize(*SIZE)

        title, body = library.read(path)
        self.title = QLineEdit(title)
        self.title.setPlaceholderText("Untitled")
        self.text = EditorView(body)
        self.status = QLabel("Saved")
        self.words = QLabel()
        self.words.setVisible(alwaysShown())
        self.wordCount = WordCount(self)
        self.setWindowTitle(title or "Untitled")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        layout.addWidget(self.title)
        layout.addWidget(self.title)
        layout.addWidget(self.text, 1)
        bottom = QHBoxLayout()
        bottom.addWidget(self.words)
        bottom.addStretch()   
        bottom.addWidget(self.status)
        layout.addLayout(bottom)

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(SAVE_DELAY)
        self.timer.timeout.connect(self.save)
        self.title.textChanged.connect(self._changed)
        self.text.bridge.changed.connect(self._changed)
        self.text.bridge.counted.connect(self._showWords)
        self.wordCount.alwaysChanged.connect(self.words.setVisible)
        QShortcut(QKeySequence.StandardKey.Save, self, self.save)
        QShortcut(QKeySequence("Ctrl+Shift+C"), self, self.wordCount.reveal)
        self.text.setFocus()

    def save(self) -> bool:
        """Save the changes. False means that they could not be saved."""
        self.timer.stop()
        if not self.pending:
            return True
        try:
            self.library.write(self.path, self.title.text(), self.text.bridge.content)
        except ERRORS:
            self.status.setText("Not saved")
            return False
        self.pending = False
        self.status.setText("Saved")
        self.saved.emit()
        return True

    def closeEvent(self, event) -> None:
        """Save before closing. If it fails, the user decides."""
        self._waitLastKeys()
        if self.save() or self._discard():
            self.closed.emit()
            event.accept()
        else:
            event.ignore()

    def _changed(self) -> None:
        self.pending = True
        self.status.setText("Saving...")
        self.setWindowTitle(self.title.text() or "Untitled")
        self.timer.start()                   # every key starts the count again
    
    def _showWords(self, total: list, selected: list) -> None:
        self.wordCount.setNumbers(total, selected)
        self.words.setText(f"Words: {amount(total[0], selected[0])}")
        self.words.setVisible(alwaysShown())    

    def _waitLastKeys(self) -> None:
        """The page works on its own: give it time to send what was just typed."""
        loop = QEventLoop()
        QTimer.singleShot(LAST_KEYS, loop.quit)
        loop.exec(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        
    def _discard(self) -> bool:
        """Ask whether to close and lose the changes."""
        buttons = QMessageBox.StandardButton
        answer = QMessageBox.warning(self, "Not saved", "The changes could not be saved. Close anyway and lose them?", buttons.Yes | buttons.No, buttons.No)
        return answer == buttons.Yes
    
class Editors(QObject):
    """The open editors: only one window for each document."""

    saved = pyqtSignal()

    def __init__(self, library: Library):
        super().__init__()
        self.library = library
        self.windows = {}                    # path -> Editor

    def open(self, path) -> None:
        """Open a document, or bring its window to the front."""
        if path not in self.windows:
            try:
                editor = Editor(self.library, path)
            except ERRORS:
                QMessageBox.warning(None, "Hanamari", "This document cannot be opened.")
                return
            editor.saved.connect(self.saved)
            editor.closed.connect(lambda: self.windows.pop(path))
            self.windows[path] = editor
        window = self.windows[path]
        window.setWindowState(window.windowState() & ~Qt.WindowState.WindowMinimized)
        window.show()
        window.raise_()
        window.activateWindow()