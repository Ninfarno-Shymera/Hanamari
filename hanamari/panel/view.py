from pathlib import Path

from PyQt6.QtCore import QObject, Qt, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QDesktopServices
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineUrlRequestInterceptor
from PyQt6.QtWebEngineWidgets import QWebEngineView


PAGE = QUrl.fromLocalFile(str(Path(__file__).resolve().parent / "web" / "editor.html"))
BACKGROUND = "#12161c"
ALLOWED = ("file", "qrc", "data", "blob")       # Everything that is not internet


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