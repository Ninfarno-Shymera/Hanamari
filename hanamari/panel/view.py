import json

from pathlib import Path
from PyQt6.QtCore import QMarginsF, QObject, Qt, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QDesktopServices, QPageLayout, QPageSize
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineUrlRequestInterceptor
from PyQt6.QtWebEngineWidgets import QWebEngineView

from hanamari.panel.word import toWord

PAGE = QUrl.fromLocalFile(str(Path(__file__).resolve().parent / "web" / "editor.html"))
BACKGROUND = "#12161c"
ALLOWED = ("file", "qrc", "data", "blob")       # Everything that is not internet
PAPER = QPageLayout(QPageSize(QPageSize.PageSizeId.Letter), QPageLayout.Orientation.Portrait, QMarginsF(1, 1, 1, 1), QPageLayout.Unit.Inch)

class Offline(QWebEngineUrlRequestInterceptor):
    """Blocks any request that goes to the internet."""

    def interceptRequest(self, info) -> None:
        info.block(info.requestUrl().scheme() not in ALLOWED)

class EditorPage(QWebEnginePage):
    """A page that never leaves the editor."""

    def acceptNavigationRequest(self, url, kind, isMainFrame) -> bool:
        return url == PAGE

class Bridge(QObject):
    """What the page can call from JavaScript. The text only passes through memory."""

    changed = pyqtSignal()
    counted = pyqtSignal(list, list) 
    findRequested = pyqtSignal()
    readingChanged = pyqtSignal(bool)
    printRequested = pyqtSignal(bool)        # every tab, or only the open one
    prepared = pyqtSignal(str)

    def __init__(self, content: str, parent=None):
        super().__init__(parent)
        self.content = content               # always the latest version

    @pyqtSlot(result=str)
    def start(self) -> str:
        """The page is ready and asks for the document."""
        return self.content

    @pyqtSlot(str)
    def change(self, content: str) -> None:
        """The user edited something."""
        self.content = content
        self.changed.emit()
    
    @pyqtSlot(str)
    def openLink(self, address: str) -> None:
        """Open a web page in the normal browser. Nothing else can be opened."""
        url = QUrl(address)
        if url.scheme() in ("http", "https"):
            QDesktopServices.openUrl(url)
   
    @pyqtSlot("QVariantList", "QVariantList")
    def count(self, total: list, selected: list) -> None:
        """The number of words or characters changed."""
        self.counted.emit(total, selected)

    @pyqtSlot(str)
    def printReady(self, tabs: str) -> None:
        """The text is ready to download."""
        self.prepared.emit(tabs)

class EditorView(QWebEngineView):
    """Shows the TipTap page inside a Qt window."""

    def __init__(self, content: str = "", parent=None):
        super().__init__(parent)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.profile = QWebEngineProfile(self)       # without a name: nothing goes to disk
        self.offline = Offline(self)
        self.profile.setUrlRequestInterceptor(self.offline)
        page = EditorPage(self.profile, self)
        page.setBackgroundColor(QColor(BACKGROUND))
        self.bridge = Bridge(content, self)
        channel = QWebChannel(self)
        channel.registerObject("bridge", self.bridge)
        page.setWebChannel(channel)
        self.setPage(page)
        self.load(PAGE)
        self.kind = ""
        self.fileDone = None 
        self.bridge.prepared.connect(self._makeFile)

    def toFile(self, kind: str, allTabs: bool, done) -> None:
        """Make a file in memory. done receives its bytes, empty if it failed."""
        self.kind = kind
        self.fileDone = done
        self.bridge.printRequested.emit(allTabs)

    def _makeFile(self, tabs: str) -> None:
        if self.kind == "pdf":
            return self._print()
        try:
            data = toWord(json.loads(tabs))
        except (KeyError, ValueError):       # something that Word does not accept
            data = b""
        self.fileDone(data)

    def _print(self) -> None:
        self.page().setBackgroundColor(QColor("white"))      # otherwise the margins come out dark
        self.page().printToPdf(self._printed, PAPER)

    def _printed(self, data) -> None:
        self.page().setBackgroundColor(QColor(BACKGROUND))
        self.fileDone(data)