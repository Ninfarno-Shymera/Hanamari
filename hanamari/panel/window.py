from PyQt6.QtGui import QIcon
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget

SIZE = (920, 620)
MIN_SIZE = (560, 400)
SIDEBAR_WIDTH = 200
MARGIN = 16
TOGGLE_SIZE = 32
ICON = "resources/icons/logo.png"

STYLE = """
MainWindow { background: #2b2b30; }
QLabel { color: #eeeeee; }
#sidebar { background: #222226; }
#title { font-size: 20px; font-weight: bold; }
#line { background: #3a3a42; }
#toggle { background: transparent; color: #baeefb; border: none; border-radius: 8px; font-size: 18px; }
#toggle:hover { background: #3a3a42; }
#section { background: transparent; color: #eeeeee; border: none; border-radius: 8px;
           padding: 10px 12px; text-align: left; font-size: 14px; }
#section:hover { background: #3a3a42; }
#section:checked { background: #70a3cd; color: #1e1e22; font-weight: bold; }
"""

def bringToFront(window: QWidget) -> None:
    """Show a window over the others, even if it was minimized or closed."""
    window.setWindowState(window.windowState() & ~Qt.WindowState.WindowMinimized)
    window.show()
    window.raise_()
    window.activateWindow()
    
class MainWindow(QWidget):
    """The program window"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("𓋇 Hanamari")
        self.setWindowIcon(QIcon(ICON))
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet(STYLE)
        self.setMinimumSize(*MIN_SIZE)
        self.resize(*SIZE)

        self.sidebar = self._buildSidebar()
        self.title = QLabel(objectName="title")
        self.title.setFixedHeight(TOGGLE_SIZE)
        self.pages = QStackedWidget()

        self.content = QVBoxLayout()
        self.content.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        self.content.setSpacing(MARGIN)
        self.content.addWidget(self.title)
        self.content.addWidget(self.pages)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.sidebar)
        layout.addLayout(self.content)

        # Outside the layouts: it stays in the corner when the sidebar goes away
        self.toggle = QPushButton("❃", self, objectName="toggle")
        self.toggle.setGeometry(MARGIN, MARGIN, TOGGLE_SIZE, TOGGLE_SIZE)
        self.toggle.clicked.connect(self.toggleSidebar)
    
    def _buildSidebar(self) -> QFrame:
        sidebar = QFrame(objectName="sidebar")
        sidebar.setFixedWidth(SIDEBAR_WIDTH)
        self.buttons = QButtonGroup(self)        # only one can be checked
        self.buttons.idClicked.connect(self.showSection)
        self.panels = QStackedWidget()
        line = QFrame(objectName="line")
        line.setFixedHeight(1)

        self.buttonList = QVBoxLayout()
        self.buttonList.setSpacing(4)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(MARGIN, TOGGLE_SIZE + MARGIN * 2, MARGIN, MARGIN)
        layout.setSpacing(MARGIN)
        layout.addWidget(self.panels, 1)
        layout.addWidget(line)
        layout.addLayout(self.buttonList)
        return sidebar

    def addSection(self, name: str, page: QWidget, panel: QWidget | None = None) -> None:
        """Add a page and its button in the sidebar."""
        index = self.pages.addWidget(page)
        self.panels.addWidget(panel or QWidget())
        button = QPushButton(name, objectName="section")
        button.setCheckable(True)
        self.buttons.addButton(button, index)
        self.buttonList.addWidget(button)
        if index == 0:
            self.showSection(0)

    def showSection(self, index: int) -> None:
        """Show one page and hide the others."""
        button = self.buttons.button(index)
        button.setChecked(True)
        self.title.setText(button.text())
        self.pages.setCurrentIndex(index)
        self.panels.setCurrentIndex(index)

    def toggleSidebar(self) -> None:
        """Open or close the sidebar."""
        opened = self.sidebar.isHidden()
        self.sidebar.setVisible(opened)
        # With the sidebar closed, the title leaves room for the button
        self.title.setIndent(0 if opened else TOGGLE_SIZE + MARGIN)