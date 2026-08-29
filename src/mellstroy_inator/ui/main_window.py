from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QAction, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSlider,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from mellstroy_inator.audio.clips import TRACK_MUSIC, TRACK_PHRASES, TRACK_VOCALS, AudioClip
from mellstroy_inator.audio.engine import AudioEngine
from mellstroy_inator.audio.render import export_mashup
from mellstroy_inator.audio.samples import ensure_demo_song, ensure_phrase_pack
from mellstroy_inator.audio.session import Session
from mellstroy_inator.audio.stems import demucs_available, separate_stems, write_stems
from mellstroy_inator.paths import exports_dir
from mellstroy_inator.ui.file_browser import FileBrowser
from mellstroy_inator.ui.mixer import MixerPanel
from mellstroy_inator.ui.theme import THEME_QSS, TRACK_COLORS
from mellstroy_inator.ui.timeline import Timeline

STEPS = [
    "1  Drop song",
    "2  Extract stems",
    "3  Cut vocals",
    "4  Drop phrase",
    "5  Morph SC",
    "6  Export",
]


class StemWorker(QThread):
    done = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(self, path: str, parent=None) -> None:
        super().__init__(parent)
        self.path = path

    def run(self) -> None:
        try:
            stems = separate_stems(self.path)
            job = Path(self.path).stem.replace(" ", "_")[:40]
            paths = write_stems(stems, job)
            self.done.emit(paths)
        except Exception as exc:
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Mellstroy-inator  ·  Меллстрой-инатор")
        self.resize(1440, 900)
        self.session = Session()
        self.engine = AudioEngine(self.session, self)
        self._stem_worker: StemWorker | None = None
        ensure_phrase_pack()
        self._build_ui()
        self._bind()
        self._refresh_steps()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        layout.addWidget(self._transport())
        layout.addWidget(self._step_bar())
        split = QSplitter(Qt.Orientation.Horizontal)
        self.browser = FileBrowser()
        split.addWidget(self.browser)
        right = QWidget()
        right_l = QVBoxLayout(right)
        right_l.setContentsMargins(0, 0, 0, 0)
        self.timeline = Timeline(self.session)
        right_l.addWidget(self.timeline, 1)
        self.mixer = MixerPanel(self.session.mixer)
        right_l.addWidget(self.mixer)
        split.addWidget(right)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([280, 1100])
        layout.addWidget(split, 1)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        status = QStatusBar()
        self.setStatusBar(status)
        self._status = QLabel("Ready  ·  drop a song on Track 1")
        status.addWidget(self._status)
        self._build_menu()

    def _transport(self) -> QWidget:
        bar = QFrame()
        bar.setObjectName("transport")
        row = QHBoxLayout(bar)
        logo = QLabel("⚡ Mellstroy-inator")
        logo.setObjectName("logo")
        row.addWidget(logo)
        sub = QLabel("Меллстрой-инатор")
        sub.setStyleSheet("color: #ff4d8d; font-weight: 700;")
        row.addWidget(sub)
        row.addSpacing(16)
        self.play_btn = QPushButton("▶  Play")
        self.play_btn.setObjectName("accent")
        self.stop_btn = QPushButton("■  Stop")
        self.razor_btn = QPushButton("✂  Razor  (S)")
        self.razor_btn.setObjectName("tool")
        self.razor_btn.setCheckable(True)
        self.extract_btn = QPushButton("Extract Stems")
        self.export_btn = QPushButton("Export Mashup")
        self.export_btn.setObjectName("primary")
        for b in (self.play_btn, self.stop_btn, self.razor_btn, self.extract_btn, self.export_btn):
            row.addWidget(b)
        row.addSpacing(12)
        row.addWidget(QLabel("BPM"))
        self.bpm_slider = QSlider(Qt.Orientation.Horizontal)
        self.bpm_slider.setRange(60, 200)
        self.bpm_slider.setValue(120)
        self.bpm_slider.setFixedWidth(120)
        self.bpm_label = QLabel("120")
        row.addWidget(self.bpm_slider)
        row.addWidget(self.bpm_label)
        row.addStretch(1)
        self.pos_label = QLabel("00:00.00")
        row.addWidget(self.pos_label)
        return bar

    def _step_bar(self) -> QWidget:
        box = QFrame()
        row = QHBoxLayout(box)
        row.setContentsMargins(4, 0, 4, 0)
        self.step_labels: list[QLabel] = []
        for text in STEPS:
            lab = QLabel(text)
            lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lab.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            lab.setStyleSheet(self._step_style(False))
            self.step_labels.append(lab)
            row.addWidget(lab)
        return box

    def _step_style(self, active: bool) -> str:
        if active:
            return "background:#ff4d8d; color:white; border-radius:8px; padding:6px 8px; font-weight:700;"
        return "background:#1c2233; color:#9aa3b5; border-radius:8px; padding:6px 8px;"

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        demo = QAction("Open Demo Song", self)
        demo.triggered.connect(self.load_demo)
        file_menu.addAction(demo)
        open_a = QAction("Open Audio on Track 1…", self)
        open_a.setShortcut(QKeySequence.StandardKey.Open)
        open_a.triggered.connect(self.open_audio)
        file_menu.addAction(open_a)
        exp = QAction("Export Mashup…", self)
        exp.setShortcut("Ctrl+E")
        exp.triggered.connect(self.export)
        file_menu.addAction(exp)
        file_menu.addSeparator()
        quit_a = QAction("Quit", self)
        quit_a.setShortcut(QKeySequence.StandardKey.Quit)
        quit_a.triggered.connect(self.close)
        file_menu.addAction(quit_a)
        help_menu = self.menuBar().addMenu("&Help")
        about = QAction("Workflow", self)
        about.triggered.connect(self.show_help)
        help_menu.addAction(about)

    def _bind(self) -> None:
        self.play_btn.clicked.connect(self.engine.toggle)
        self.stop_btn.clicked.connect(self._stop_home)
        self.razor_btn.toggled.connect(self.timeline.canvas.set_razor)
        self.extract_btn.clicked.connect(self.extract_stems)
        self.export_btn.clicked.connect(self.export)
        self.bpm_slider.valueChanged.connect(self._set_bpm)
        self.browser.file_activated.connect(self._from_browser)
        self.timeline.drop_file.connect(self._on_drop)
        self.timeline.seek.connect(self.engine.seek)
        self.timeline.clips_changed.connect(self._on_clips)
        self.timeline.extract_requested.connect(self.extract_stems)
        self.mixer.changed.connect(self._mixer_changed)
        self.mixer.xy_changed.connect(self._set_xy)
        self.engine.position_changed.connect(self._on_pos)
        self.engine.meters.connect(self.mixer.set_meters)
        self.engine.stopped.connect(lambda: self.play_btn.setText("▶  Play"))
        QShortcut(QKeySequence(Qt.Key.Key_Space), self, self._space)
        QShortcut(QKeySequence("S"), self, self._toggle_razor)
        QShortcut(QKeySequence("Home"), self, lambda: self.engine.seek(0.0))

    def _set_bpm(self, value: int) -> None:
        self.session.bpm = float(value)
        self.bpm_label.setText(str(value))
        self.timeline.canvas.update()

    def _set_xy(self, x: float, y: float) -> None:
        self.session.morph.set_xy(x, y)
        self.engine.invalidate()

    def _mixer_changed(self) -> None:
        self.engine.invalidate()
        self._refresh_steps()

    def _space(self) -> None:
        self.engine.toggle()
        self.play_btn.setText("⏸  Pause" if self.engine.playing else "▶  Play")

    def _toggle_razor(self) -> None:
        self.razor_btn.toggle()

    def _stop_home(self) -> None:
        self.engine.stop()
        self.engine.seek(0.0)
        self.play_btn.setText("▶  Play")

    def _on_pos(self, t: float) -> None:
        m, s = divmod(t, 60)
        self.pos_label.setText(f"{int(m):02d}:{s:05.2f}")
        self.timeline.set_playhead(t)
        if self.engine.playing:
            self.play_btn.setText("⏸  Pause")

    def _on_clips(self) -> None:
        self.engine.invalidate()
        self._refresh_steps()
        self.timeline.canvas._refresh_size()

    def _from_browser(self, path: str) -> None:
        # Samples go to phrases; other audio to music if empty else phrases
        samples = {p["path"] for p in ensure_phrase_pack()}
        track = TRACK_PHRASES if path in samples else TRACK_MUSIC
        t = self.engine.position if track == TRACK_PHRASES else 0.0
        self._place_audio(track, t, path, auto_stems=track == TRACK_MUSIC)

    def _on_drop(self, track: int, t: float, path: str) -> None:
        self._place_audio(track, t, path, auto_stems=track == TRACK_MUSIC)

    def _place_audio(self, track: int, t: float, path: str, auto_stems: bool = False) -> None:
        color = TRACK_COLORS[track]
        clip = AudioClip(path=path, track=track, start=max(0.0, t), color=color)
        if track == TRACK_MUSIC:
            # one main song occupies the lane from 0
            for existing in list(self.session.clips_on(TRACK_MUSIC)):
                self.session.remove_clip(existing)
            clip.start = 0.0
            self.session.song_path = path
            self.session.stems_ready = False
        self.session.add_clip(clip)
        self.engine.invalidate()
        self.timeline.canvas._refresh_size()
        self._refresh_steps()
        self._status.setText(f"Loaded {Path(path).name} → Track {track + 1}")
        if auto_stems:
            self.extract_stems()

    def open_audio(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Open audio", str(Path.home()), "Audio (*.wav *.mp3)")
        if path:
            self._place_audio(TRACK_MUSIC, 0.0, path, auto_stems=True)

    def load_demo(self) -> None:
        path = ensure_demo_song()
        self._place_audio(TRACK_MUSIC, 0.0, path, auto_stems=True)

    def extract_stems(self) -> None:
        path = self.session.song_path
        if not path:
            QMessageBox.information(self, "Stems", "Drop a song on Track 1 first.")
            return
        if self._stem_worker and self._stem_worker.isRunning():
            return
        backend = "Demucs" if demucs_available() else "built-in HPSS"
        self._status.setText(f"Extracting stems ({backend})…")
        self.progress.show()
        self.extract_btn.setEnabled(False)
        self._stem_worker = StemWorker(path, self)
        self._stem_worker.done.connect(self._stems_ready)
        self._stem_worker.failed.connect(self._stems_failed)
        self._stem_worker.start()

    @pyqtSlot(dict)
    def _stems_ready(self, paths: dict) -> None:
        self.progress.hide()
        self.extract_btn.setEnabled(True)
        self.session.stem_paths = paths
        self.session.stems_ready = True
        for clip in list(self.session.clips_on(TRACK_MUSIC) + self.session.clips_on(TRACK_VOCALS)):
            self.session.remove_clip(clip)
        inst = paths.get("instrumental") or paths.get("other")
        vocals = paths.get("vocals")
        if inst:
            self.session.add_clip(AudioClip(path=inst, track=TRACK_MUSIC, start=0.0, color=TRACK_COLORS[0], name="Instrumental"))
        if vocals:
            self.session.add_clip(AudioClip(path=vocals, track=TRACK_VOCALS, start=0.0, color=TRACK_COLORS[1], name="Vocals"))
        self.engine.invalidate()
        self.timeline.canvas._refresh_size()
        self._refresh_steps()
        extra = ", ".join(k for k in ("drums", "bass", "other", "vocals") if k in paths)
        self._status.setText(f"Stems ready ({extra}). Cut vocals on Track 2, drop a phrase on Track 3.")

    @pyqtSlot(str)
    def _stems_failed(self, message: str) -> None:
        self.progress.hide()
        self.extract_btn.setEnabled(True)
        QMessageBox.warning(self, "Stem extraction failed", message)
        self._status.setText("Stem extraction failed")

    def export(self) -> None:
        default = str(exports_dir() / "mashup.wav")
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Mashup", default, "WAV (*.wav);;MP3 (*.mp3)"
        )
        if not path:
            return
        try:
            dest = export_mashup(self.session, path)
        except Exception as exc:
            QMessageBox.warning(self, "Export failed", str(exc))
            return
        self._status.setText(f"Exported {dest}")
        QMessageBox.information(self, "Export Mashup", f"Saved:\n{dest}")
        self._refresh_steps(exported=True)

    def _refresh_steps(self, exported: bool = False) -> None:
        step = 6 if exported else self.session.workflow_step()
        if self.session.clips_on(TRACK_PHRASES) and self.session.stems_ready and self.session.vocals_edited:
            step = 5 if not exported else 6
        for i, lab in enumerate(self.step_labels, start=1):
            lab.setStyleSheet(self._step_style(i == step))

    def show_help(self) -> None:
        QMessageBox.information(
            self,
            "Workflow",
            "1. Drop a song on Track 1 (Бит & Драмка).\n"
            "2. Stems extract automatically (Demucs or built-in HPSS).\n"
            "3. Razor tool (S) cuts Track 2 vocals. Delete unwanted regions.\n"
            "4. Drag a Mellstroy phrase onto Track 3 into the gap.\n"
            "5. Music → Morph SC MAIN, phrases → SIDECHAIN. XY pad default 0.5 / 0.5.\n"
            "6. Export Mashup to WAV or MP3.\n\n"
            "Right-click a clip: Pitch Shift, Make Unique, Fit to Tempo, Split, Delete.",
        )
