from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget

from mellstroy_inator.audio.session import MixerChannel, MixerState
from mellstroy_inator.ui.morph_pad import MorphPad


class Strip(QWidget):
    changed = pyqtSignal()

    def __init__(self, channel: MixerChannel, accent: str, parent=None) -> None:
        super().__init__(parent)
        self.channel = channel
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        title = QLabel(channel.name)
        title.setWordWrap(True)
        title.setStyleSheet(f"color: {accent}; font-weight: 700; font-size: 11px;")
        layout.addWidget(title)
        self.meter = QLabel("▁")
        self.meter.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.meter)
        self.fader = QSlider(Qt.Orientation.Vertical)
        self.fader.setRange(-48, 12)
        self.fader.setValue(int(channel.gain_db))
        self.fader.setFixedHeight(140)
        self.fader.valueChanged.connect(self._on_fader)
        layout.addWidget(self.fader, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.db_label = QLabel("0 dB")
        self.db_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.db_label)
        row = QHBoxLayout()
        self.mute_btn = QPushButton("M")
        self.mute_btn.setCheckable(True)
        self.mute_btn.setFixedWidth(28)
        self.mute_btn.toggled.connect(self._on_mute)
        self.solo_btn = QPushButton("S")
        self.solo_btn.setCheckable(True)
        self.solo_btn.setFixedWidth(28)
        self.solo_btn.toggled.connect(self._on_solo)
        row.addWidget(self.mute_btn)
        row.addWidget(self.solo_btn)
        layout.addLayout(row)
        self.setFixedWidth(92)

    def _on_fader(self, value: int) -> None:
        self.channel.gain_db = float(value)
        self.db_label.setText(f"{value:+d} dB" if value else "0 dB")
        self.changed.emit()

    def _on_mute(self, on: bool) -> None:
        self.channel.mute = on
        self.changed.emit()

    def _on_solo(self, on: bool) -> None:
        self.channel.solo = on
        self.changed.emit()

    def set_meter(self, peak: float) -> None:
        blocks = "▁▂▃▄▅▆▇█"
        idx = int(max(0, min(7, peak * 8)))
        self.meter.setText(blocks[idx])


class MixerPanel(QWidget):
    changed = pyqtSignal()
    xy_changed = pyqtSignal(float, float)

    def __init__(self, mixer: MixerState, parent=None) -> None:
        super().__init__(parent)
        self.mixer = mixer
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 8)
        self.strips = {
            "music": Strip(mixer.music, "#3de0c6"),
            "phrases": Strip(mixer.phrases, "#ff4d8d"),
            "morph": Strip(mixer.morph, "#c084fc"),
            "vocals": Strip(mixer.vocals, "#f5c542"),
            "master": Strip(mixer.master, "#ffffff"),
        }
        for strip in self.strips.values():
            strip.changed.connect(self.changed)
            layout.addWidget(strip)
        pad_box = QVBoxLayout()
        label = QLabel("Morph SC  ·  XY")
        label.setStyleSheet("color: #c084fc; font-weight: 700;")
        pad_box.addWidget(label)
        self.pad = MorphPad()
        self.pad.changed.connect(self.xy_changed)
        pad_box.addWidget(self.pad, alignment=Qt.AlignmentFlag.AlignHCenter)
        route = QLabel("CH1 → MAIN\nCH2 → SIDECHAIN\nCH3 → MASTER + dry vox")
        route.setObjectName("hint")
        pad_box.addWidget(route)
        pad_box.addStretch(1)
        layout.addLayout(pad_box)
        layout.addStretch(1)

    def set_meters(self, levels: dict) -> None:
        mapping = {
            "music": "music",
            "phrases": "phrases",
            "morph": "morph",
            "vocals": "vocals",
            "master": "master",
        }
        for key, strip_key in mapping.items():
            if key in levels:
                self.strips[strip_key].set_meter(levels[key])
