from cryptography.exceptions import InvalidTag
from PyQt6.QtCore import QEventLoop, QObject, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget

from hanamari.panel.menus import Menus
from hanamari.panel.panels import TitlePanel
from hanamari.panel.view import EditorView
from hanamari.panel.window import ICON, bringToFront
from hanamari.vault.library import Library
from hanamari.panel.words import WordCount, alwaysShown, amount
from hanamari.panel.export import DownloadPanel, askPath
from hanamari.panel.shortcuts import ShortcutsPanel

SIZE = (960, 700)
MARGIN = 24
SAVE_DELAY = 1000           # Pause without typing before saving (ms)
ERRORS = (InvalidTag, OSError, ValueError)      # What can fail with a document
LAST_KEYS = 150             # Wait before closing: the page sends the last keys (ms)
ARROW = "resources/icons/gallery/arrow.svg"
ARROW_SIZE = 36

STYLE = """
Editor { background: #12161c; }
QLineEdit { background: transparent; color: #eeeeee; border: none; font-size: 22px; font-weight: bold; }
QLabel { color: #9a9aa5; font-size: 12px; }
#hide { background: transparent; border: none; border-radius: 6px; padding: 2px 12px; }
#hide:hover { background: #34404f; }
"""

class Editor(QWidget):
    """The window of one document. It saves by itself."""

    saved = pyqtSignal()
    closed = pyqtSignal()
    newRequested = pyqtSignal()
    copyRequested = pyqtSignal(str)
    galleryRequested = pyqtSignal()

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
        self.reading = QLabel("Reading (Ctrl+Shift+R to write)")
        self.reading.hide()
        self.wordCount = WordCount(self)
        self.copyPanel = TitlePanel(self, "Title of the copy", "Make a copy")
        self.copyPanel.chosen.connect(self.copyRequested) 
        self.downloadPanel = DownloadPanel(self)
        self.downloadPanel.chosen.connect(self._download)
        self.setWindowTitle(title or "Untitled")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        self._buildMenus()
        self.shortcuts = ShortcutsPanel(self)
        hide = QPushButton(QIcon(ARROW), "", objectName="hide")
        hide.setIconSize(QSize(ARROW_SIZE, ARROW_SIZE))
        hide.setToolTip("Menus (Ctrl+Shift+F)")
        hide.setFocusPolicy(Qt.FocusPolicy.NoFocus)      # the text keeps the focus
        hide.clicked.connect(self.menus.toggle)
        top = QHBoxLayout()
        top.addWidget(self.title)
        top.addWidget(hide)
        layout.addLayout(top)
        layout.addWidget(self.menus)
        layout.addWidget(self.text, 1)
        bottom = QHBoxLayout()
        bottom.addWidget(self.words)
        bottom.addWidget(self.reading)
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

    def _buildMenus(self) -> None:
        self.menus = Menus(self)
        self.menus.add("File", [
            ("New", "Ctrl+N", self.newRequested.emit),
            ("Open gallery", "Ctrl+O", self.galleryRequested.emit),
            ("Make a copy", "", self._askCopy),
            ("Download", "Ctrl+Shift+D", self.downloadPanel.reveal),
            None,
            ("Save", "Ctrl+S", self.save),
            ("Close", "Ctrl+W", self.close),
        ])
        self.menus.add("View", [
            ("Find and replace", "Ctrl+F", self._find),
            ("Word count", "Ctrl+Shift+C", self.wordCount.reveal),
            ("Reading mode", "Ctrl+Shift+R", self._toggleReading),
            None,
            ("Hide menus", "Ctrl+Shift+F", self.menus.toggle),
            ("Shortcuts", "F1", lambda: self.shortcuts.reveal()),
        ])

    def _askCopy(self) -> None:
        self.copyPanel.ask(f"Copy of {self.title.text() or 'Untitled'}")

    def _toggleReading(self) -> None:
        reading = self.reading.isHidden()
        self.reading.setVisible(reading)
        self.title.setReadOnly(reading)
        self.text.setFocus()
        self.text.bridge.readingChanged.emit(reading)

    def _download(self, kind: str, allTabs: bool) -> None:
        path = askPath(self, self.title.text(), kind)
        if path:
            self.status.setText("Downloading...")
            self.text.toFile(kind, allTabs, lambda data: self._writeFile(path, data))
            
    def _writeFile(self, path, data: bytes) -> None:
        try:
            if not data:
                raise OSError("empty file")
            path.write_bytes(data)
            self.status.setText("Downloaded")
        except OSError:
            self.status.setText("Not downloaded")
            QMessageBox.warning(self, "Hanamari", "The file could not be saved. Is it open in another program?")
            
    def _find(self) -> None:
        self.text.setFocus()
        self.text.bridge.findRequested.emit()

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
    galleryRequested = pyqtSignal()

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
                return self._warn("This document cannot be opened.")
            editor.saved.connect(self.saved)
            editor.closed.connect(lambda: self.windows.pop(path))
            editor.newRequested.connect(self.new)
            editor.copyRequested.connect(lambda title: self.copy(path, title))
            editor.galleryRequested.connect(self.galleryRequested)
            self.windows[path] = editor
        bringToFront(self.windows[path])

    def new(self, title: str = "", body: str = "", cover: bytes = b"") -> None:
        """Create a document and open it. Without anything, it starts empty."""
        try:
            path = self.library.create()
            self.library.write(path, title, body, cover)
        except ERRORS:
            return self._warn("The document could not be created.")
        self.saved.emit()
        self.open(path)

    def copy(self, path, title: str) -> None:
        """Create another document with the same text and cover."""
        if not self.windows[path].save():
            return                               # the editor already says "Not saved"
        try:
            body = self.library.read(path)[1]
            cover = self.library.cover(path)
        except ERRORS:
            return self._warn("This document could not be copied.")
        self.new(title, body, cover)
        
    def _warn(self, text: str) -> None:
        QMessageBox.warning(None, "Hanamari", text)