from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import (
    QAction,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QWheelEvent,
)
from PyQt6.QtWidgets import (
    QInputDialog,
    QMenu,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from mellstroy_inator.audio.clips import (
    TRACK_MUSIC,
    TRACK_NAMES,
    TRACK_PHRASES,
    TRACK_VOCALS,
    AudioClip,
)
from mellstroy_inator.audio.session import Session
from mellstroy_inator.ui.theme import LANE, TRACK_COLORS

HEADER_W = 168
RULER_H = 28
TRACK_H = 92
PPS_MIN, PPS_MAX = 24, 260


class TimelineCanvas(QWidget):
    clips_changed = pyqtSignal()
    seek = pyqtSignal(float)
    drop_file = pyqtSignal(int, float, str)
    extract_requested = pyqtSignal()

    def __init__(self, session: Session, parent=None) -> None:
        super().__init__(parent)
        self.session = session
        self.pps = 80.0
        self.playhead = 0.0
        self.razor = False
        self.selected: AudioClip | None = None
        self._drag_clip: AudioClip | None = None
        self._drag_offset = 0.0
        self._fade_clip: AudioClip | None = None
        self._fade_which: str | None = None
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._refresh_size()

    def _refresh_size(self) -> None:
        width = HEADER_W + int(max(self.session.duration(), 12) * self.pps) + 80
        self.setMinimumSize(width, RULER_H + TRACK_H * 3 + 8)
        self.update()

    def set_playhead(self, t: float) -> None:
        self.playhead = t
        self.update()

    def set_razor(self, on: bool) -> None:
        self.razor = on
        self.setCursor(Qt.CursorShape.SplitHCursor if on else Qt.CursorShape.ArrowCursor)
        self.update()

    def time_at(self, x: float) -> float:
        return max(0.0, (x - HEADER_W) / self.pps)

    def x_at(self, t: float) -> float:
        return HEADER_W + t * self.pps

    def track_at(self, y: float) -> int | None:
        y -= RULER_H
        if y < 0:
            return None
        idx = int(y // TRACK_H)
        return idx if 0 <= idx < 3 else None

    def clip_at(self, pos) -> AudioClip | None:
        track = self.track_at(pos.y())
        if track is None:
            return None
        t = self.time_at(pos.x())
        hits = [c for c in self.session.clips_on(track) if c.start <= t <= c.end]
        return hits[-1] if hits else None

    def paintEvent(self, event) -> None:  # noqa: ARG002
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#0e1016"))
        self._paint_ruler(p)
        for track in range(3):
            self._paint_track(p, track)
        x = int(self.x_at(self.playhead))
        p.setPen(QPen(QColor("#ffffff"), 1.5))
        p.drawLine(x, RULER_H, x, self.height())
        p.end()

    def _paint_ruler(self, p: QPainter) -> None:
        p.fillRect(0, 0, self.width(), RULER_H, QColor("#12141c"))
        p.setPen(QColor("#8b93a7"))
        beat = 60.0 / max(self.session.bpm, 1)
        t = 0.0
        bar = 0
        while self.x_at(t) < self.width():
            x = int(self.x_at(t))
            if abs(t / (beat * 4) - round(t / (beat * 4))) < 1e-4:
                p.setPen(QColor("#e8eaed"))
                p.drawText(x + 4, 18, f"{bar + 1}")
                p.setPen(QPen(QColor("#3de0c6"), 1))
                p.drawLine(x, 20, x, RULER_H)
                bar += 1
            else:
                p.setPen(QPen(QColor("#2a2f3e"), 1))
                p.drawLine(x, 22, x, RULER_H)
            t += beat

    def _paint_track(self, p: QPainter, track: int) -> None:
        y = RULER_H + track * TRACK_H
        p.fillRect(HEADER_W, y, self.width() - HEADER_W, TRACK_H, QColor(LANE[track]))
        p.setPen(QPen(QColor("#232636"), 1))
        p.drawLine(0, y + TRACK_H, self.width(), y + TRACK_H)
        p.fillRect(0, y, HEADER_W, TRACK_H, QColor("#161821"))
        p.setPen(QColor(TRACK_COLORS[track]))
        font = QFont()
        font.setBold(True)
        p.setFont(font)
        p.drawText(10, y + 28, f"Track {track + 1}")
        p.setPen(QColor("#cfd3dc"))
        font.setBold(False)
        font.setPointSize(9)
        p.setFont(font)
        p.drawText(10, y + 48, TRACK_NAMES[track])
        routes = ("→ CH1 Carrier", "→ Master dry", "→ CH2 Sidechain")
        p.setPen(QColor("#6b7386"))
        p.drawText(10, y + 68, routes[track])
        if track == TRACK_MUSIC:
            p.setPen(QColor("#3de0c6"))
            p.drawText(10, y + 84, "Extract Stems")
        beat = 60.0 / max(self.session.bpm, 1)
        p.setPen(QPen(QColor(255, 255, 255, 18), 1))
        t = 0.0
        while self.x_at(t) < self.width():
            p.drawLine(int(self.x_at(t)), y, int(self.x_at(t)), y + TRACK_H)
            t += beat
        for clip in self.session.clips_on(track):
            self._paint_clip(p, clip, y)

    def _paint_clip(self, p: QPainter, clip: AudioClip, y: int) -> None:
        x = self.x_at(clip.start)
        w = max(8.0, clip.duration * self.pps)
        rect = QRectF(x, y + 8, w, TRACK_H - 16)
        color = QColor(clip.color or TRACK_COLORS[clip.track])
        if clip is self.selected:
            color = color.lighter(120)
        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        fill = QColor(color)
        fill.setAlpha(200)
        grad.setColorAt(0.0, fill.lighter(130))
        grad.setColorAt(1.0, fill.darker(130))
        path = QPainterPath()
        path.addRoundedRect(rect, 6, 6)
        p.fillPath(path, grad)
        p.setPen(QPen(QColor("#ffffff") if clip is self.selected else color.darker(140), 1.4))
        p.drawPath(path)
        bins = max(8, int(w) - 8)
        try:
            peaks = clip.peaks(bins)
        except Exception:
            peaks = None
        if peaks is not None and len(peaks):
            mid = rect.center().y()
            amp = rect.height() * 0.38
            p.setPen(QPen(QColor(255, 255, 255, 180), 1))
            for i, pk in enumerate(peaks):
                px = rect.left() + 4 + i
                h = float(pk) * amp
                p.drawLine(int(px), int(mid - h), int(px), int(mid + h))
        p.setPen(QColor("#0b1220"))
        p.drawText(rect.adjusted(8, 4, -8, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, clip.name)
        # fade handles
        if clip.fade_in > 0:
            fx = rect.left() + clip.fade_in * self.pps
            p.setPen(QPen(QColor(255, 255, 255, 80), 1))
            p.drawLine(QPointF(rect.left(), rect.bottom()), QPointF(fx, rect.top()))
        p.setBrush(QColor("#ffffff"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(rect.topLeft() + QPointF(6, 10), 4, 4)
        p.drawEllipse(rect.topRight() + QPointF(-10, 10), 4, 4)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and event.position().x() < HEADER_W:
            track = self.track_at(event.position().y())
            if track == TRACK_MUSIC and event.position().y() > RULER_H + 70:
                self.extract_requested.emit()
                return
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() < RULER_H:
            self.seek.emit(self.time_at(event.position().x()))
            return
        clip = self.clip_at(event.position())
        if event.button() == Qt.MouseButton.RightButton:
            if clip:
                self.selected = clip
                self.update()
                self._context_menu(clip, event.globalPosition().toPoint())
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self.razor:
            target = clip
            if target:
                self.session.split_clip(target, self.time_at(event.position().x()))
                self.clips_changed.emit()
                self._refresh_size()
            return
        self.selected = clip
        if clip:
            t = self.time_at(event.position().x())
            x = event.position().x()
            left = self.x_at(clip.start)
            right = self.x_at(clip.end)
            if abs(x - left) < 8:
                self._fade_clip, self._fade_which = clip, "in"
            elif abs(x - right) < 8:
                self._fade_clip, self._fade_which = clip, "out"
            else:
                self._drag_clip = clip
                self._drag_offset = t - clip.start
        else:
            self.seek.emit(self.time_at(event.position().x()))
        self.update()

    def mouseMoveEvent(self, event) -> None:
        t = self.time_at(event.position().x())
        if self._fade_clip and self._fade_which == "in":
            self._fade_clip.fade_in = max(0.0, min(t - self._fade_clip.start, (self._fade_clip.duration or 0) * 0.45))
            self.update()
            return
        if self._fade_clip and self._fade_which == "out":
            self._fade_clip.fade_out = max(0.0, min(self._fade_clip.end - t, (self._fade_clip.duration or 0) * 0.45))
            self.update()
            return
        if self._drag_clip:
            self._drag_clip.start = max(0.0, t - self._drag_offset)
            self._refresh_size()
            return

    def mouseReleaseEvent(self, event) -> None:  # noqa: ARG002
        if self._drag_clip or self._fade_clip:
            self.clips_changed.emit()
        self._drag_clip = None
        self._fade_clip = None
        self._fade_which = None

    def wheelEvent(self, event: QWheelEvent) -> None:
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            factor = 1.1 if delta > 0 else 0.9
            self.pps = float(max(PPS_MIN, min(PPS_MAX, self.pps * factor)))
            self._refresh_size()
            event.accept()
        else:
            super().wheelEvent(event)

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        track = self.track_at(event.position().y())
        if track is None:
            return
        t = self.time_at(event.position().x())
        path = None
        if event.mimeData().hasUrls():
            path = event.mimeData().urls()[0].toLocalFile()
        elif event.mimeData().hasText():
            path = event.mimeData().text()
        if path and Path(path).is_file():
            self.drop_file.emit(track, t, path)
        event.acceptProposedAction()

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and self.selected:
            self.session.remove_clip(self.selected)
            self.selected = None
            self.clips_changed.emit()
            self._refresh_size()
        elif event.key() == Qt.Key.Key_S:
            self.set_razor(not self.razor)
        else:
            super().keyPressEvent(event)

    def _context_menu(self, clip: AudioClip, global_pos: QPoint) -> None:
        menu = QMenu(self)
        pitch = menu.addMenu("Pitch Shift")
        for st in range(-12, 13):
            act = pitch.addAction(f"{st:+d} st" if st else "0 st (original)")
            act.setCheckable(True)
            act.setChecked(clip.pitch == st)
            act.triggered.connect(lambda _=False, s=st, c=clip: self._set_pitch(c, s))
        unique = QAction("Make Unique", self)
        unique.triggered.connect(lambda: self._make_unique(clip))
        menu.addAction(unique)
        warp = QAction("Time-Warp / Fit to Tempo", self)
        warp.triggered.connect(lambda: self._fit_tempo(clip))
        menu.addAction(warp)
        menu.addSeparator()
        split = QAction("Split at Playhead", self)
        split.triggered.connect(lambda: self._split_playhead(clip))
        menu.addAction(split)
        delete = QAction("Delete", self)
        delete.triggered.connect(lambda: self._delete(clip))
        menu.addAction(delete)
        fade = QAction("Reset Fades", self)
        fade.triggered.connect(lambda: self._reset_fades(clip))
        menu.addAction(fade)
        menu.exec(global_pos)

    def _set_pitch(self, clip: AudioClip, st: int) -> None:
        clip.pitch = int(st)
        self.clips_changed.emit()
        self.update()

    def _make_unique(self, clip: AudioClip) -> None:
        clone = clip.make_unique()
        self.session.replace_clip(clip, clone)
        self.selected = clone
        self.clips_changed.emit()
        self.update()

    def _fit_tempo(self, clip: AudioClip) -> None:
        bpm, ok = QInputDialog.getDouble(
            self, "Fit to Tempo", "Native clip BPM (project is {:.1f}):".format(self.session.bpm), 120.0, 40.0, 300.0, 1
        )
        if not ok:
            return
        clip.fit_to_tempo(self.session.bpm, bpm)
        self.clips_changed.emit()
        self._refresh_size()

    def _split_playhead(self, clip: AudioClip) -> None:
        self.session.split_clip(clip, self.playhead)
        self.clips_changed.emit()
        self._refresh_size()

    def _delete(self, clip: AudioClip) -> None:
        self.session.remove_clip(clip)
        if self.selected is clip:
            self.selected = None
        self.clips_changed.emit()
        self._refresh_size()

    def _reset_fades(self, clip: AudioClip) -> None:
        clip.fade_in = 0.02
        clip.fade_out = 0.04
        self.clips_changed.emit()
        self.update()


class Timeline(QWidget):
    clips_changed = pyqtSignal()
    seek = pyqtSignal(float)
    drop_file = pyqtSignal(int, float, str)
    extract_requested = pyqtSignal()

    def __init__(self, session: Session, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(False)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.canvas = TimelineCanvas(session)
        self.scroll.setWidget(self.canvas)
        layout.addWidget(self.scroll)
        self.canvas.clips_changed.connect(self.clips_changed)
        self.canvas.seek.connect(self.seek)
        self.canvas.drop_file.connect(self.drop_file)
        self.canvas.extract_requested.connect(self.extract_requested)

    def set_playhead(self, t: float) -> None:
        self.canvas.set_playhead(t)
        x = int(self.canvas.x_at(t))
        self.scroll.ensureVisible(x, 0, 80, 0)
