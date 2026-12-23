import math
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QPoint, QPointF, QRectF, QTimer, QElapsedTimer, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QFont, QFontMetrics, QPen, QPolygonF, QGuiApplication, QCursor

# --- Geometry: every cell is a diamond; neighbours share an edge ---
STEP_X = 38             # Half the width of a cell (px)
STEP_Y = 52             # Half the height of a cell (px)
FILL = 0.93             # Drawn size / cell size
PADDING = 20            # Space around the cells inside the window (room for the glow)
COLLAPSE_MS = 250       # Delay before folding the submenu when the pointer leaves
CENTER_DEAD = 10        # The center is the corner shared by 4 cells: nothing is hit near it
REVEAL_MIN = 0.3        # A submenu cell can be hit once it has come out this far

# --- Effects ---
IDLE_SCALE = 0.84       # Size of a main cell when it is not highlighted
OPEN_SCALE = 0.94       # Size of a main cell whose submenu is showing
SUB_SCALE = 0.55        # Submenu cells rest as small crystals
CONFIRM_SCALE = 0.85    # Yes / No cells at rest
HOVER_TAU = 0.06        # Seconds the grow / light-up takes (smaller = snappier)
REVEAL_TAU = 0.08       # Seconds the cells take to come out from behind their parent
TICK_MS = 16            # The animation timer only runs while something is moving
SETTLE = 0.006          # Closer than this to its goal, a value snaps there (and the timer can stop)
IDLE_ALPHA = 175        # How "switched off" a resting cell looks (0-255)
GLOW = ((1.30, 22), (1.18, 38), (1.08, 60))     # (size, opacity) of the glow rings

# --- Look ---
MAIN_COLOR = QColor(186, 238, 251)
TOP_COLOR = QColor(112, 163, 205)
LEFT_COLOR = QColor(112, 163, 205)
RIGHT_COLOR = QColor(112, 163, 205)
BOTTOM_COLOR = QColor(112, 163, 205)
DISABLED_COLOR = QColor(150, 150, 165)
YES_COLOR = QColor(86, 231, 214)
NO_COLOR = QColor(244, 225, 193)
TEXT_DARK = QColor(30, 25, 45)
TEXT_LIGHT = QColor(255, 255, 255)
FONT = QFont("Sous Cheffe", 9, QFont.Weight.Bold)

ARROWS = {
    Qt.Key.Key_Left: (-1, 0),
    Qt.Key.Key_Right: (1, 0),
    Qt.Key.Key_Up: (0, -1),
    Qt.Key.Key_Down: (0, 1),
}


def defaultOptions(hidden=False, hibernating=False):
    """The menu as data. 'cell' is (column, row) on the diamond grid; (0, 0) is the hole
    between the four main cells. The labels depend on the current state of Hana."""
    return [
        {"id": "quit", "label": "Quit", "cell": (0, 1), "color": BOTTOM_COLOR},
        {
            "id": "show" if hidden else "hide",
            "label": "Show" if hidden else "Hide",
            "cell": (-1, 0),
            "color": LEFT_COLOR,
            "children": [
                {
                    "id": "wake" if hibernating else "hibernate",
                    "label": "Wake" if hibernating else "Hibernate",
                    "cell": (-3, 0),
                },
            ],
        },
        {
            "id": "chat",
            "label": "Chat",
            "cell": (1, 0),
            "color": RIGHT_COLOR,
            "children": [
                {"id": "clearChat", "label": "Clear", "cell": (2, -1), "confirm": True},
                {"id": "history", "label": "History", "cell": (2, 1)},
            ],
        },
        {"id": "app", "label": "App", "cell": (0, -1), "color": TOP_COLOR, "enabled": False},
    ]


def mix(a, b, t):
    """Blend two colors (alpha included). t = 0 gives a, t = 1 gives b."""
    t = max(0.0, min(1.0, t))
    return QColor(
        round(a.red() + (b.red() - a.red()) * t),
        round(a.green() + (b.green() - a.green()) * t),
        round(a.blue() + (b.blue() - a.blue()) * t),
        round(a.alpha() + (b.alpha() - a.alpha()) * t),
    )


class Cell:
    """One crystal. (cx, cy) is its final center, (a, b) its half-sizes, relative to the menu center.
    scale / lit / reveal are the animated values; tScale / tLit / tReveal are what they head towards."""

    def __init__(self, id, label, cx, cy, a, b, color, kind, enabled=True, parent=None, lattice=None, home=(0.0, 0.0)):
        self.id = id
        self.label = label
        self.cx, self.cy = cx, cy
        self.a, self.b = a, b
        self.color = color
        self.kind = kind            # "main", "child", "yes" or "no"
        self.enabled = enabled
        self.parent = parent        # id of the main cell (for children)
        self.lattice = lattice      # (column, row) on the grid
        self.needsConfirm = False   # True if choosing it asks Yes / No first
        self.home = home            # where it comes out from (behind its parent)
        self.scale = self.lit = self.reveal = 0.0
        self.tScale = self.tLit = self.tReveal = 0.0
        self.font = self._fitFont()

    def _fitFont(self):
        """The text shrinks until its longest word fits inside the diamond."""
        font = QFont(FONT)
        if self.a < STEP_X:
            font.setPointSize(max(6, FONT.pointSize() - 1))
        width = self.a * 1.4
        words = self.label.replace("\n", " ").split(" ")
        while font.pointSize() > 6 and max(QFontMetrics(font).horizontalAdvance(w) for w in words) > width:
            font.setPointSize(font.pointSize() - 1)
        return font

    def contains(self, x, y):
        return abs(x - self.cx) / self.a + abs(y - self.cy) / self.b <= 1.0


class Menu(QWidget):
    """Diamond menu around a point. Input: setOptions(), showAt(). Output: chosen(actionId)."""

    chosen = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        # NoDropShadowWindowHint: Qt gives Popup windows a Windows shadow unless told otherwise
        self.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)

        self._mains = []
        self._children = {}         # id of a main cell -> its child cells
        self._origin = QPoint()     # where the menu center is inside the window
        self._openMain = None       # main cell whose submenu is showing
        self._hover = None
        self._confirming = None     # child waiting for Yes / No
        self._confirmCells = []
        self._shown = False

        self._collapse = QTimer(self)
        self._collapse.setSingleShot(True)
        self._collapse.setInterval(COLLAPSE_MS)
        self._collapse.timeout.connect(self._fold)

        self._clock = QElapsedTimer()
        self._ticker = QTimer(self)
        self._ticker.setInterval(TICK_MS)
        self._ticker.timeout.connect(self._tick)

        self.setOptions(defaultOptions())

    # --- Public API ---

    def setOptions(self, options):
        """Build the cells from the data and size the window to fit every possible cell."""
        self._mains = []
        self._children = {}
        everyCell = []
        for option in options:
            cx, cy = self._center(option["cell"])
            main = Cell(option["id"], option["label"], cx, cy, STEP_X, STEP_Y,
                        MAIN_COLOR, "main", option.get("enabled", True), lattice=option["cell"])
            self._mains.append(main)
            everyCell.append(main)
            kids = []
            for child in option.get("children", []):
                kx, ky = self._center(child["cell"])
                kid = Cell(child["id"], child["label"], kx, ky, STEP_X, STEP_Y,
                           option.get("color", MAIN_COLOR), "child", child.get("enabled", True),
                           main.id, home=(main.cx, main.cy))
                kid.needsConfirm = bool(child.get("confirm"))
                kids.append(kid)
                everyCell.append(kid)
                if kid.needsConfirm:
                    everyCell.extend(self._makeConfirmCells(kid))
            self._children[main.id] = kids

        left = min(c.cx - c.a for c in everyCell)
        top = min(c.cy - c.b for c in everyCell)
        right = max(c.cx + c.a for c in everyCell)
        bottom = max(c.cy + c.b for c in everyCell)
        self._origin = QPoint(int(-left) + PADDING, int(-top) + PADDING)
        self.setFixedSize(int(right - left) + 2 * PADDING, int(bottom - top) + 2 * PADDING)
        self._reset()

    def showAt(self, point):
        """Open the menu with its center on `point` (screen coordinates), kept inside the screen."""
        screen = QGuiApplication.screenAt(point) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        left = point.x() - self._origin.x()
        top = point.y() - self._origin.y()
        left = max(area.left(), min(left, area.right() + 1 - self.width()))
        top = max(area.top(), min(top, area.bottom() + 1 - self.height()))
        self._shown = True
        self._reset()
        self.move(left, top)
        self.show()
        self.setFocus()

    def showCentered(self):
        """Open in the middle of the screen where the cursor is (when there is no sprite)."""
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        self.showAt(screen.availableGeometry().center())

    # --- Cells ---

    @staticmethod
    def _center(lattice):
        return lattice[0] * STEP_X, lattice[1] * STEP_Y

    def _makeConfirmCells(self, child):
        """Two small diamonds, Yes and No, stuck to the child on the side facing away from its
        parent (so they always belong to the cell that asked, whether it is above or below)."""
        main = next(m for m in self._mains if m.id == child.parent)
        a, b = STEP_X / 2, STEP_Y / 2
        if main.lattice[0] != 0:
            # left / right groups: one above the other, on the outer side
            side = 1 if main.lattice[0] > 0 else -1
            x = child.cx + side * child.a * 0.75
            spots = ((x, child.cy - child.b * 0.75), (x, child.cy + child.b * 0.75))
        else:
            # top / bottom groups: side by side, on the outer side
            side = 1 if main.lattice[1] > 0 else -1
            y = child.cy + side * child.b * 0.75
            spots = ((child.cx - child.a * 0.75, y), (child.cx + child.a * 0.75, y))
        home = (child.cx, child.cy)
        yes = Cell(child.id, "Sí", spots[0][0], spots[0][1], a, b, YES_COLOR, "yes", home=home)
        no = Cell(child.id, "No", spots[1][0], spots[1][1], a, b, NO_COLOR, "no", home=home)
        return [yes, no]

    def _allCells(self):
        cells = list(self._mains)
        for kids in self._children.values():
            cells += kids
        return cells + self._confirmCells

    def _visible(self):
        """The cells that are showing (and so can be reached with the pointer)."""
        cells = list(self._mains)
        if self._openMain is not None:
            cells += self._children.get(self._openMain, [])
        if self._confirming is not None:
            cells += self._confirmCells
        return cells

    def _cellAt(self, pos):
        x, y = pos.x() - self._origin.x(), pos.y() - self._origin.y()
        if abs(x) + abs(y) < CENTER_DEAD:
            return None                 # opening the menu never activates anything
        for cell in reversed(self._visible()):      # the one drawn on top wins
            if cell.kind != "main" and cell.reveal < REVEAL_MIN:
                continue                # still hidden behind its parent
            if cell.contains(x, y):     # the whole cell counts, not the shrunk drawing: no dead gaps
                return cell
        return None

    def _mainAtLattice(self, lattice):
        for main in self._mains:
            if main.lattice == lattice:
                return main
        return None

    # --- State and animation ---

    def _reset(self):
        self._collapse.stop()
        self._openMain = None
        self._hover = None
        self._confirming = None
        self._confirmCells = []
        for cell in self._allCells():
            cell.reveal = 0.0
            cell.lit = 0.0
            cell.scale = (IDLE_SCALE if cell.kind == "main" else SUB_SCALE) * 0.6
        self._updateTargets()

    def _fold(self):
        self._openMain = None
        self._hover = None
        self._confirming = None
        self._confirmCells = []
        self._updateTargets()

    def _setOpen(self, mainId):
        if mainId != self._openMain:
            self._openMain = mainId
            self._confirming = None
            self._confirmCells = []

    def _updateTargets(self):
        """Decide what every cell should head towards, and start animating."""
        shown = 1.0 if self._shown else 0.0
        for main in self._mains:
            isOpen = main.id == self._openMain
            main.tReveal = shown
            if not main.enabled:
                main.tScale, main.tLit = IDLE_SCALE, 0.0
            elif main is self._hover:
                main.tScale, main.tLit = 1.0, 1.0
            elif isOpen:
                main.tScale, main.tLit = OPEN_SCALE, 0.45
            else:
                main.tScale, main.tLit = IDLE_SCALE, 0.0
            for kid in self._children[main.id]:
                kid.tReveal = 1.0 if (isOpen and self._shown) else 0.0
                hot = kid is self._hover and kid.enabled
                if hot:
                    kid.tScale, kid.tLit = 1.0, 1.0
                elif kid is self._confirming:
                    kid.tScale, kid.tLit = 1.0, 0.55      # stays big and half lit while it waits for Yes / No
                else:
                    kid.tScale, kid.tLit = SUB_SCALE, 0.0
        for cell in self._confirmCells:
            cell.tReveal = 1.0
            hot = cell is self._hover
            cell.tScale, cell.tLit = (1.0, 1.0) if hot else (CONFIRM_SCALE, 0.0)
        if not self._ticker.isActive():
            self._clock.start()
            self._ticker.start()
        self.update()

    def _tick(self):
        dt = min(self._clock.restart() / 1000.0, 0.05)
        kHover = 1 - math.exp(-dt / HOVER_TAU)
        kReveal = 1 - math.exp(-dt / REVEAL_TAU)
        busy = False
        for cell in self._allCells():
            for name, goal, k in (("scale", cell.tScale, kHover), ("lit", cell.tLit, kHover), ("reveal", cell.tReveal, kReveal)):
                value = getattr(cell, name)
                if abs(goal - value) > SETTLE:
                    value += (goal - value) * k
                    busy = True
                else:
                    value = goal
                setattr(cell, name, value)
        self.update()
        if not busy:
            self._ticker.stop()         # at rest the menu costs nothing

    def hideEvent(self, event):
        self._shown = False
        self._ticker.stop()
        self._collapse.stop()
        super().hideEvent(event)

    def _activate(self, cell):
        if not cell.enabled:
            return
        if cell.kind == "no":
            self._confirming = None
            self._confirmCells = []
            self._updateTargets()
            return
        if cell.kind == "child" and cell.needsConfirm and self._confirming is not cell:
            self._confirming = cell
            self._confirmCells = self._makeConfirmCells(cell)
            self._updateTargets()
            return
        self.chosen.emit(cell.id)       # also for "yes": its id is the confirmed action
        self.close()

    # --- Events ---

    def mouseMoveEvent(self, e):
        cell = self._cellAt(e.position())
        self._hover = cell
        if cell is None:
            self._collapse.start()
        else:
            self._collapse.stop()
            if cell.kind == "main":
                self._setOpen(cell.id)
            elif cell.kind == "child":
                self._setOpen(cell.parent)
        self._updateTargets()

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            self.close()
            return
        cell = self._cellAt(e.position())
        if cell is None:
            self.close()
        else:
            self._activate(cell)

    def keyPressEvent(self, e):
        key = e.key()
        if key == Qt.Key.Key_Escape:
            if self._confirming is not None:
                self._confirming = None
                self._confirmCells = []
                self._updateTargets()
            else:
                self.close()
        elif key in ARROWS:
            main = self._mainAtLattice(ARROWS[key])
            if main is not None:
                self._collapse.stop()
                self._hover = main
                self._setOpen(main.id)
                self._updateTargets()
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self._hover is not None:
                self._activate(self._hover)
        else:
            super().keyPressEvent(e)

    # --- Painting ---

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(QPointF(self._origin))
        # Back to front: Yes/No, then submenus, then the main cells (so submenus come out from behind)
        order = list(self._confirmCells)
        for kids in self._children.values():
            order += kids
        order += self._mains
        for cell in order:
            if cell.reveal > 0.01:
                self._paintCell(painter, cell)

    @staticmethod
    def _diamond(a, b):
        return QPolygonF([QPointF(0, -b), QPointF(a, 0), QPointF(0, b), QPointF(-a, 0)])

    def _paintCell(self, painter, cell):
        r = cell.reveal
        x = cell.home[0] + (cell.cx - cell.home[0]) * r       # comes out from behind its parent
        y = cell.home[1] + (cell.cy - cell.home[1]) * r
        scale = max(0.01, cell.scale * (0.35 + 0.65 * r))

        base = QColor(cell.color if cell.enabled else DISABLED_COLOR)
        resting = QColor(base.darker(135))
        resting.setAlpha(IDLE_ALPHA)
        lit = QColor(base.lighter(112))
        body = mix(resting, lit, cell.lit)
        body.setAlpha(round(body.alpha() * min(1.0, r)))

        a, b = cell.a * FILL, cell.b * FILL
        painter.save()
        painter.translate(x, y)
        painter.scale(scale, scale)
        painter.setPen(Qt.PenStyle.NoPen)

        if cell.lit > 0.03 and cell.enabled:                  # glow rings
            for size, opacity in GLOW:
                ring = QColor(lit)
                ring.setAlpha(round(opacity * cell.lit * min(1.0, r)))
                painter.setBrush(ring)
                painter.drawPolygon(self._diamond(a * size, b * size))

        top, right, bottom, left, center = QPointF(0, -b), QPointF(a, 0), QPointF(0, b), QPointF(-a, 0), QPointF(0, 0)
        facets = ((top, left, center, 125), (top, right, center, 108), (right, bottom, center, 90), (bottom, left, center, 100))
        for p1, p2, p3, percent in facets:                    # four facets = a cut gem
            shade = QColor(body.lighter(percent) if percent >= 100 else body.darker(round(10000 / percent)))
            shade.setAlpha(body.alpha())
            painter.setBrush(shade)
            painter.drawPolygon(QPolygonF([p1, p2, p3]))

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(255, 255, 255, round((120 + 110 * cell.lit) * min(1.0, r))), 1.2))
        painter.drawPolygon(self._diamond(a, b))

        # The label shows once the crystal is big enough to read
        if cell.kind == "child":
            labelAlpha = max(0.0, min(1.0, (cell.scale - 0.62) / 0.3))
        else:
            labelAlpha = 1.0
        if labelAlpha > 0.02:
            if not cell.enabled:
                textColor = QColor(255, 255, 255, 140)
            else:
                textColor = QColor(TEXT_DARK if base.lightness() > 150 else TEXT_LIGHT)
            textColor.setAlpha(round(textColor.alpha() * labelAlpha * min(1.0, r)))
            painter.setFont(cell.font)
            painter.setPen(textColor)
            rect = QRectF(-cell.a * 0.7, -cell.b * 0.5, cell.a * 1.4, cell.b)
            flags = Qt.AlignmentFlag.AlignCenter.value | Qt.TextFlag.TextWordWrap.value
            painter.drawText(rect, flags, cell.label)
        painter.restore()