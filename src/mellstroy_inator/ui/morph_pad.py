from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QRadialGradient
from PyQt6.QtWidgets import QWidget


class MorphPad(QWidget):
    """Morph SC XY pad. Default center (0.5, 0.5)."""

    changed = pyqtSignal(float, float)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._x = 0.5
        self._y = 0.5
        self.setMinimumSize(160, 160)
        self.setMaximumSize(220, 220)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setToolTip("Morph SC · X: morph amount  ·  Y: voice / rhythm")

    def values(self) -> tuple[float, float]:
        return self._x, self._y

    def set_values(self, x: float, y: float, emit: bool = False) -> None:
        self._x = max(0.0, min(1.0, x))
        self._y = max(0.0, min(1.0, y))
        self.update()
        if emit:
            self.changed.emit(self._x, self._y)

    def paintEvent(self, event) -> None:  # noqa: ARG002
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        try:
            self._paint(p)
        finally:
            p.end()

    def _paint(self, p: QPainter) -> None:
        r = QRectF(self.rect().adjusted(18, 16, -18, -28))
        grad = QLinearGradient(r.topLeft(), r.bottomRight())
        grad.setColorAt(0.0, QColor("#12352f"))
        grad.setColorAt(0.5, QColor("#1a1424"))
        grad.setColorAt(1.0, QColor("#3a1024"))
        p.setBrush(grad)
        p.setPen(QPen(QColor("#2c3550"), 1))
        p.drawRoundedRect(r, 10, 10)
        p.setPen(QPen(QColor(255, 255, 255, 28), 1))
        p.drawLine(QPointF(r.center().x(), r.top()), QPointF(r.center().x(), r.bottom()))
        p.drawLine(QPointF(r.left(), r.center().y()), QPointF(r.right(), r.center().y()))
        cx = r.left() + self._x * r.width()
        cy = r.bottom() - self._y * r.height()
        glow = QRadialGradient(QPointF(cx, cy), 22)
        glow.setColorAt(0.0, QColor(255, 77, 141, 160))
        glow.setColorAt(1.0, QColor(255, 77, 141, 0))
        p.setBrush(glow)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), 22, 22)
        p.setBrush(QColor("#3de0c6"))
        p.setPen(QPen(QColor("#ffffff"), 1))
        p.drawEllipse(QPointF(cx, cy), 7, 7)
        p.setPen(QColor("#8b93a7"))
        font = QFont()
        font.setPointSize(8)
        p.setFont(font)
        p.drawText(self.rect().adjusted(4, 0, -4, -4), Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter, "CARRIER  ←  X  →  MORPH")
        p.save()
        p.translate(12, self.height() / 2 + 30)
        p.rotate(-90)
        p.drawText(0, 0, "RHYTHM  ·  VOICE")
        p.restore()

    def mousePressEvent(self, event) -> None:
        self._from_mouse(event.position())

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._from_mouse(event.position())

    def _from_mouse(self, pos: QPointF) -> None:
        r = self.rect().adjusted(18, 16, -18, -28)
        x = (pos.x() - r.left()) / max(1.0, r.width())
        y = (r.bottom() - pos.y()) / max(1.0, r.height())
        self.set_values(x, y, emit=True)
