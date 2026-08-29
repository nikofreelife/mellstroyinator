"""Playback engine: cached full mix for consistent Morph SC, low-latency output."""

from __future__ import annotations

import numpy as np
from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from mellstroy_inator.audio.dsp import DEFAULT_SR
from mellstroy_inator.audio.session import Session

BLOCK = 1024


class AudioEngine(QObject):
    position_changed = pyqtSignal(float)
    stopped = pyqtSignal()
    meters = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, session: Session, parent=None) -> None:
        super().__init__(parent)
        self.session = session
        self.sr = DEFAULT_SR
        self.position = 0.0
        self.playing = False
        self._stream = None
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._use_sounddevice = False
        self._cache: np.ndarray | None = None
        self._sd = None

    def invalidate(self) -> None:
        self._cache = None

    def mix(self) -> np.ndarray:
        if self._cache is None:
            self._cache = self.session.render_all()
        return self._cache

    def seek(self, t: float) -> None:
        self.position = max(0.0, float(t))
        self.position_changed.emit(self.position)

    def play(self) -> None:
        if self.playing:
            return
        self.mix()
        self.playing = True
        if self._sd is None:
            try:
                import sounddevice as sd

                self._sd = sd
                self._use_sounddevice = True
            except Exception:
                self._use_sounddevice = False
        if self._use_sounddevice:
            try:
                self._stream = self._sd.OutputStream(
                    samplerate=self.sr,
                    channels=2,
                    blocksize=BLOCK,
                    dtype="float32",
                    callback=self._sd_callback,
                )
                self._stream.start()
            except Exception as exc:
                self._use_sounddevice = False
                self.error.emit(str(exc))
        self._timer.start()

    def stop(self) -> None:
        self.playing = False
        self._timer.stop()
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
        self.stopped.emit()

    def toggle(self) -> None:
        if self.playing:
            self.stop()
        else:
            self.play()

    def _slice(self, frames: int) -> np.ndarray:
        mix = self.mix()
        i = int(self.position * self.sr)
        if i >= len(mix):
            self.position = 0.0
            i = 0
        chunk = mix[i : i + frames]
        if len(chunk) < frames:
            pad = np.zeros((frames, 2), dtype=np.float32)
            pad[: len(chunk)] = chunk
            chunk = pad
            self.position = 0.0
        else:
            self.position += frames / self.sr
        return chunk

    def _sd_callback(self, outdata, frames, time_info, status) -> None:  # noqa: ARG002
        outdata[:] = self._slice(frames)

    def _tick(self) -> None:
        if not self.playing:
            return
        if not self._use_sounddevice:
            self._slice(BLOCK)
        mix = self.mix()
        i = int(self.position * self.sr)
        window = mix[max(0, i) : max(0, i) + BLOCK]
        peak = float(np.max(np.abs(window))) if window.size else 0.0
        self.meters.emit({"master": peak, "music": peak, "morph": peak, "phrases": 0.0, "vocals": 0.0})
        self.position_changed.emit(self.position)
