import math
import re
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QPlainTextEdit, QPushButton, QGraphicsEffect
from PyQt6.QtCore import Qt, QPoint, QRect, QRectF, QPropertyAnimation, QVariantAnimation, QEasingCurve, QTimer, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QFont, QFontMetrics, QPalette, QPen, QPixmap, QLinearGradient, QRegion, QTextDocument, QTextOption, QAbstractTextDocumentLayout

try:
    import pyphen
    _DICTIONARY = pyphen.Pyphen(lang="es")
except ImportError:
    _DICTIONARY = None

WIDTH_FRACT = 0.25      # Starting width in fraction
MIN_WIDTH = 320         # Minimum width in pixels
MAX_WIDTH = 0.50        # Maximum width in fraction
EDGE = 10               # Thickness to resize the panel
GRIP_HEIGHT_FRACT = 0.30  # The handle is a quarter of the height, centered
GRIP_PILL = 98          # Length of the central grab (px)
MARGIN = 10             # Magin between window and content
SPACING = 8             # Distance between bubbles
SLIDE_MS = 250          # Duration to in/out panel
GROW_MS = 500           # Duration to deploy up
FADE_HEIGHT = 100        # Height of the soft fade at the top edge of the messages

BUBBLE_FRACT = 0.75      # A bubble takes up at most 3/4
BUBBLE_MAX = 480        # And no more than this in pixels
BUBBLE_PAD = 12
BUBBLE_RADIUS = 14
HYPHEN_MIN_LETTERS = 10
SLACK = 2

PANEL_COLOR = QColor(25, 25, 30, 5)
PANEL_BORDER = QColor(0, 0, 0, 0)
PANEL_RADIUS = 16
GRIP_LINE_COLOR = QColor(245, 190, 220, 70)
GRIP_COLOR = QColor(225, 170, 200, 200)
USER_COLOR = QColor(201, 192, 232)
MODEL_COLOR = QColor(235, 235, 245)
TEXT_COLOR = QColor(20, 20, 25)

INPUT_STYLE = ("background-color: #2b2b30; color: #eeeeee; border: none;" "border-radius: 14px; padding: 6px 10px;")
BUTTON_STYLE = ("background-color: #c9c0e8; color: #202025; border: none;" "border-radius: 15px; font-weight: bold; font-size: 14px")

FONT = QFont("Times New Roman", 11)
MAX_LINES = 5
BUTTON_SIZE = 30

SOFT_HYPHEN = "\u00ad"

def hyphenate(text):
    """Mark where long words can be split (by syllables)."""
    if _DICTIONARY is None:
        return text

    def mark(match):
        word = match.group()
        if len(word) > HYPHEN_MIN_LETTERS:
            return _DICTIONARY.inserted(word, hyphen=SOFT_HYPHEN)
        return word
    return re.sub(r"\w+", mark, text)

class Bubble(QWidget):
    """A message bubble. Measure the text once and draw within that same rectangle."""

    def __init__(self, text, sender, maxTextWidth, parent=None):
        super().__init__(parent)
        self.color = USER_COLOR if sender == "user" else MODEL_COLOR

        self.doc = QTextDocument(self)
        self.doc.setDefaultFont(FONT)
        self.doc.setDocumentMargin(0)
        option = QTextOption()
        # Break between words; if a word fits on no line, break it anywhere
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.doc.setDefaultTextOption(option)
        self.doc.setPlainText(hyphenate(text))

        self.setMaxTextWidth(maxTextWidth)

    def setMaxTextWidth(self, maxTextWidth):
        """Measure the bubble again (on creation and when the chat is resized)."""
        self.doc.setTextWidth(maxTextWidth)
        width = math.ceil(self.doc.idealWidth()) + SLACK
        self.doc.setTextWidth(width)
        height = math.ceil(self.doc.size().height())
        self.setFixedSize(width + 2 * BUBBLE_PAD, height + 2 * BUBBLE_PAD)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.color)
        painter.drawRoundedRect(QRectF(self.rect()), BUBBLE_RADIUS, BUBBLE_RADIUS)

        painter.translate(BUBBLE_PAD, BUBBLE_PAD)
        context = QAbstractTextDocumentLayout.PaintContext()
        palette = context.palette
        palette.setColor(QPalette.ColorRole.Text, TEXT_COLOR)
        context.palette = palette
        self.doc.documentLayout().draw(painter, context)

class InputBox(QPlainTextEdit):
    """Text box that expands as you type. Enter to submit; Shift+Enter to start a new line."""
    submitted = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFont(FONT)
        self.setPlaceholderText("Write here...")
        self.setStyleSheet(INPUT_STYLE)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.textChanged.connect(self._fit)
        self._fit()

    def _fit(self):
        lines = max(1, min(MAX_LINES, round(self.document().size().height())))
        lineHeight = QFontMetrics(FONT).lineSpacing()
        # 12 = vertical padding of the style; +4 = frame slack
        self.setFixedHeight(int(lines * lineHeight + 2 * self.document().documentMargin() + 12 + 4))

    def keyPressEvent(self, e):
        isEnter = e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        if isEnter and not (e.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.submitted.emit()
            return
        super().keyPressEvent(e)

class EdgeGrip(QWidget):
    """Handle on the left edge: a line with a grab in the middle. Drag it to resize the chat."""
    def __init__(self, parent):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.SizeHorCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.fillRect(self.rect(), QColor(255, 255, 255, 2))
        cx = self.width() / 2
        painter.setBrush(GRIP_LINE_COLOR)
        painter.drawRoundedRect(QRectF(cx - 1, 0, 2, self.height()), 1, 1)
        painter.setBrush(GRIP_COLOR)
        painter.drawRoundedRect(QRectF(cx - 3, (self.height() - GRIP_PILL) / 2, 6, GRIP_PILL), 3, 3)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            handle = self.window().windowHandle()
            if handle is not None:
                handle.startSystemResize(Qt.Edge.LeftEdge)    

class EdgeFade(QGraphicsEffect):
    """Hides everything above `edge` and fades the content in over `fade` pixels below it."""

    def __init__(self, fade, parent=None):
        super().__init__(parent)
        self._fade = fade
        self._edge = 0

    def setEdge(self, y):
        if int(y) != self._edge:
            self._edge = int(y)
            self.update()

    def draw(self, painter):
        pixmap, offset = self.sourcePixmap(Qt.CoordinateSystem.LogicalCoordinates)
        if pixmap.isNull():
            return
        faded = QPixmap(pixmap)
        width = pixmap.width() / pixmap.devicePixelRatio()
        top = self._edge - offset.y()
        mask = QPainter(faded)
        mask.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        if top > 0:
            mask.fillRect(QRectF(0, 0, width, top), QColor(0, 0, 0, 0))
        gradient = QLinearGradient(0, top, 0, top + self._fade)
        gradient.setColorAt(0.0, QColor(0, 0, 0, 0))
        gradient.setColorAt(1.0, QColor(0, 0, 0, 255))
        mask.fillRect(QRectF(0, max(0, top), width, self._fade + min(0, top)), gradient)
        mask.end()
        painter.drawPixmap(offset, faded)

class Chat(QWidget):
    """Chat docked to the right edge, full height. Input: addMessage(). Output: messageSent."""

    messageSent = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumWidth(MIN_WIDTH)

        self._screen = QApplication.primaryScreen()
        self._sessionWidth = None
        self._open = False
        self._busy = False
        self._lastWidth = 0
        self._reveal = 0.0
        self.bubbles = []

        root = QVBoxLayout(self)
        root.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        root.setSpacing(SPACING)

        # History with scroll
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setStyleSheet("background: transparent; border: none;")
        self.scroll.viewport().setAutoFillBackground(False)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.box = QWidget()
        self.box.setAutoFillBackground(False)
        self.messages = QVBoxLayout(self.box)
        self.messages.setContentsMargins(0, 0, 0, 0)
        self.messages.setSpacing(SPACING)
        self.messages.addStretch(1)
        self.scroll.setWidget(self.box)
        self._edgeFade = EdgeFade(FADE_HEIGHT, self)
        self.scroll.setGraphicsEffect(self._edgeFade)
        root.addWidget(self.scroll, 1)

        # It always scrolls down to the last message as the content grows
        bar = self.scroll.verticalScrollBar()
        bar.rangeChanged.connect(lambda _min, maximum: bar.setValue(maximum))

        # Writing row
        row = QHBoxLayout()
        row.setSpacing(SPACING)
        self.input = InputBox()
        self.input.submitted.connect(self._send)
        self.button = QPushButton("↑")
        self.button.setFixedSize(BUTTON_SIZE, BUTTON_SIZE)
        self.button.setStyleSheet(BUTTON_STYLE)
        self.button.clicked.connect(self._send)
        row.addWidget(self.input, 1)
        row.addWidget(self.button, 0, Qt.AlignmentFlag.AlignBottom)
        root.addLayout(row, 0)
        root.setAlignment(row, Qt.AlignmentFlag.AlignBottom)

        self.grip = EdgeGrip(self)
        self.grip.hide()

        # The window only MOVES (self._slide); the deploy is painted inside (self._grow)
        self._slide = QPropertyAnimation(self, b"pos", self)
        self._grow = QVariantAnimation(self)
        self._grow.valueChanged.connect(self._setReveal)
        self._setReveal(0.0)

        self._relayoutTimer = QTimer(self)
        self._relayoutTimer.setSingleShot(True)
        self._relayoutTimer.setInterval(16)
        self._relayoutTimer.timeout.connect(self._relayout)

    # Public API
    def useScreen(self, screen):
        """Monitor where the panel lives"""
        self._screen = screen

    def isOpen(self):
        return self._open

    def toggle(self):
        if self._open:
            self.slideOut()
        else:
            self.slideIn()

    def addMessage(self, text, sender="model"):
        """sender: 'user' (right) | sender: 'model' (left)"""
        bubble = Bubble(text, sender, self._textWidth())
        self.bubbles.append(bubble)
        line = QHBoxLayout()
        line.setContentsMargins(0, 0, 0, 0)
        if sender == "user":
            line.addStretch(1)
            line.addWidget(bubble)
        else:
            line.addWidget(bubble)
            line.addStretch(1)
        self.messages.addLayout(line)

    def slideIn(self):
        """Enter from outside the screen"""
        if self._open or self._busy:
            return
        self._busy = True
        area = self._area()
        self.setMaximumWidth(max(MIN_WIDTH, int(area.width() * MAX_WIDTH)))
        self._setReveal(0.0)
        right = area.x() + area.width()
        self.setGeometry(QRect(right, area.y(), self._width(), area.height()))
        self.show()
        self._slideTo(QPoint(right - self._width(), area.y()), QEasingCurve.Type.OutCubic, self._growUp)

    def slideOut(self):
        """slides upward"""
        if not self._open or self._busy:
            return
        self._busy = True
        self._open = False
        self.grip.hide() 
        self._growTo(0.0, QEasingCurve.Type.InOutCubic, self._leave)

    # Animations
    @staticmethod
    def _reconnect(animation, slot):
        try:
            animation.finished.disconnect()
        except TypeError:
            pass
        animation.finished.connect(slot)

    def _slideTo(self, target, curve, then):
        self._reconnect(self._slide, then)
        self._slide.setDuration(SLIDE_MS)
        self._slide.setEasingCurve(curve)
        self._slide.setStartValue(self.pos())
        self._slide.setEndValue(target)
        self._slide.start()

    def _growTo(self, value, curve, then):
        self._reconnect(self._grow, then)
        self._grow.setDuration(GROW_MS)
        self._grow.setEasingCurve(curve)
        self._grow.setStartValue(float(self._reveal))
        self._grow.setEndValue(float(value))
        self._grow.start()

    def _panelTop(self):
        """Y (in the window) of the panel's top edge, which rises with _reveal."""
        bar = self._barHeight()
        return self.height() - (bar + (self.height() - bar) * self._reveal)

    def _setReveal(self, value):
        self._reveal = float(value)
        if self._reveal <= 0.02:
            self.scroll.clearMask()
            self.scroll.setVisible(False)
            self.update()
            return
        if not self.scroll.isVisible():
            self.scroll.setVisible(True)
        
        if self._reveal >= 0.999:
            self._edgeFade.setEdge(0)
        else:
            self._edgeFade.setEdge(int(self._panelTop()) + MARGIN // 2 - self.scroll.y())
        self.update()

    def _growUp(self):
        self._growTo(1.0, QEasingCurve.Type.InOutCubic, self._opened)

    def _opened(self):
        self._open = True
        self._busy = False
        self.grip.show()
        self.input.setFocus()

    def _leave(self):
        area = self._area()
        target = QPoint(area.x() + area.width(), self.y())
        self._slideTo(target, QEasingCurve.Type.InCubic, self._hidden)

    def _hidden(self):
        self.hide()
        self._busy = False

    # Measures

    def _area(self):
        return self._screen.availableGeometry()

    def _width(self):
        area = self._area()
        wanted = self._sessionWidth or int(area.width() * WIDTH_FRACT)
        return max(MIN_WIDTH, min(int(area.width() * MAX_WIDTH), wanted))

    def _barHeight(self):
        return self.input.height() + 2 * MARGIN

    def _textWidth(self):
        usable = self._width() - 2 * MARGIN
        bubble = min(BUBBLE_MAX, int(usable * BUBBLE_FRACT))
        return max(60, bubble - 2 * BUBBLE_PAD)

    def _relayout(self):
        width = self._textWidth()
        for bubble in self.bubbles:
            bubble.setMaxTextWidth(width)

    # Events

    def _send(self):
        text = self.input.toPlainText().strip()
        if not text:
            return
        self.input.clear()
        self.addMessage(text, "user")
        self.messageSent.emit(text)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        gripHeight = int(self.height() * GRIP_HEIGHT_FRACT)
        self.grip.setGeometry(0, (self.height() - gripHeight) // 2, EDGE, gripHeight)
        self.grip.raise_()
        if self.width() != self._lastWidth:
            self._lastWidth = self.width()
            if self._open:
                self._sessionWidth = self.width()
            self._relayoutTimer.start()        

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(PANEL_BORDER, 1))
        painter.setBrush(PANEL_COLOR)
        top = self._panelTop()
        rect = QRectF(0.5, top + 0.5, self.width() - 1, self.height() - top - 1)
        painter.drawRoundedRect(rect, PANEL_RADIUS, PANEL_RADIUS)

    def showEvent(self, event):
        super().showEvent(event)
        self.activateWindow()
        self.input.setFocus()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self.slideOut()
        else:
            super().keyPressEvent(e)
        