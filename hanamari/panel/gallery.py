from cryptography.exceptions import InvalidTag
from PyQt6.QtCore import QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QImage, QKeySequence, QPainter, QPainterPath, QPixmap, QShortcut
from PyQt6.QtWidgets import QLabel, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget

from hanamari.vault.library import Library

COVER_SIZE = 150            # Side of the cover in a card (px)
CARD_SIZE = QSize(174, 206)
RADIUS = 10
RECENT_MAX = 6
ADD_SIZE = 52               # The + button
ADD_MARGIN = 20
BLANK_COLOR = QColor("#3a3a42")     # Card without a cover
PATH = Qt.ItemDataRole.UserRole     # Where each item keeps the path of its document

STYLE = """
QListWidget { background: transparent; border: none; outline: none; color: #eeeeee; font-size: 13px; }
QListWidget::item { border-radius: 10px; padding: 6px; }
QListWidget::item:hover { background: #3a3a42; }
QListWidget::item:selected { background: #3a3a42; color: #baeefb; }
QListWidget::item:disabled { color: #77777f; }
QLabel { color: #9a9aa5; font-size: 12px; }
#add { background: #baeefb; color: #1e1e22; border: none; border-radius: 26px; font-size: 26px; }
#add:hover { background: #70a3cd; }
QScrollBar:vertical { background: transparent; width: 8px; }
QScrollBar::handle:vertical { background: #55555f; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
"""

class Gallery(QWidget):
    """Every document as a card, and a short list with the recent ones."""

    openRequested = pyqtSignal(object)       # path of the document

    def __init__(self, library: Library):
        super().__init__()
        self.library = library
        self.setStyleSheet(STYLE)

        self.cards = QListWidget()
        self.cards.setViewMode(QListWidget.ViewMode.IconMode)
        self.cards.setResizeMode(QListWidget.ResizeMode.Adjust)     # rearrange with the width
        self.cards.setMovement(QListWidget.Movement.Static)         # cards cannot be dragged
        self.cards.setIconSize(QSize(COVER_SIZE, COVER_SIZE))
        self.cards.setGridSize(CARD_SIZE)
        self.cards.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)     # smooth
        self.cards.itemClicked.connect(self._open)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.cards)

        self.add = QPushButton("+", self, objectName="add")
        self.add.setFixedSize(ADD_SIZE, ADD_SIZE)
        self.add.clicked.connect(self._create)
        QShortcut(QKeySequence("Ctrl+N"), self, self._create)

        self.recentPanel = self._buildRecent()
        self.refresh()

    def refresh(self) -> None:
        """Read the folder again."""
        self.cards.clear()
        self.recent.clear()
        for path, title in self.library.documents():
            card = self._item(path, title)
            card.setIcon(self._coverIcon(path))
            card.setSizeHint(CARD_SIZE)
            self.cards.addItem(card)
            if title is not None and self.recent.count() < RECENT_MAX:
                self.recent.addItem(self._item(path, title))

    def resizeEvent(self, event) -> None:
        """Keep the + button in the bottom right corner."""
        super().resizeEvent(event)
        self.add.move(self.width() - ADD_SIZE - ADD_MARGIN, self.height() - ADD_SIZE - ADD_MARGIN)

    def _buildRecent(self) -> QWidget:
        """The list for the sidebar."""
        panel = QWidget()
        panel.setStyleSheet(STYLE)
        self.recent = QListWidget()
        self.recent.itemClicked.connect(self._open)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("Recent"))
        layout.addWidget(self.recent)
        return panel

    def _open(self, item: QListWidgetItem) -> None:
        if item.flags() & Qt.ItemFlag.ItemIsEnabled:     # the unreadable ones do nothing
            self.openRequested.emit(item.data(PATH))

    def _create(self) -> None:
        path = self.library.create()
        self.refresh()
        self.openRequested.emit(path)

    def _item(self, path, title: str | None) -> QListWidgetItem:
        """One entry of a list. A document that cannot be read is disabled."""
        item = QListWidgetItem("Unreadable" if title is None else title or "Untitled")
        item.setData(PATH, path)
        item.setToolTip(item.text())
        if title is None:
            item.setFlags(Qt.ItemFlag.NoItemFlags)
        return item

    def _coverIcon(self, path) -> QIcon:
        """The cover cropped to a rounded square, or a blank one."""
        try:
            image = QImage.fromData(self.library.cover(path))
        except (InvalidTag, ValueError):
            image = QImage()

        ratio = self.devicePixelRatioF()
        pixmap = QPixmap(round(COVER_SIZE * ratio), round(COVER_SIZE * ratio))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        square = QRectF(0, 0, COVER_SIZE, COVER_SIZE)
        shape = QPainterPath()
        shape.addRoundedRect(square, RADIUS, RADIUS)

        painter = QPainter(pixmap)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        painter.fillPath(shape, BLANK_COLOR)
        if not image.isNull():
            side = min(image.width(), image.height())
            crop = QRectF((image.width() - side) / 2, (image.height() - side) / 2, side, side)
            painter.setClipPath(shape)
            painter.drawImage(square, image, crop)
        painter.end()

        icon = QIcon(pixmap)                     # the same image in every state: Qt would tint it
        icon.addPixmap(pixmap, QIcon.Mode.Selected)
        icon.addPixmap(pixmap, QIcon.Mode.Disabled)
        return icon