from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QDir, QMimeData, QSize, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QFileSystemModel
from PyQt6.QtWidgets import (
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QTabWidget,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from mellstroy_inator.audio.samples import ensure_phrase_pack

MIME_AUDIO = "application/x-mellstroy-audio"


class SampleList(QListWidget):
    def mimeTypes(self) -> list[str]:
        return ["text/uri-list", MIME_AUDIO]

    def mimeData(self, items):  # type: ignore[override]
        mime = QMimeData()
        paths = []
        for item in items:
            path = item.data(Qt.ItemDataRole.UserRole)
            if path:
                paths.append(path)
        if paths:
            mime.setUrls([QUrl.fromLocalFile(paths[0])])
            mime.setText(paths[0])
            mime.setData(MIME_AUDIO, paths[0].encode("utf-8"))
        return mime


class FileBrowser(QTabWidget):
    file_activated = pyqtSignal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumWidth(240)
        self._build_files_tab()
        self._build_samples_tab()

    def _build_files_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.addWidget(QLabel("Локальные файлы  ·  .wav / .mp3"))
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Фильтр…")
        layout.addWidget(self.filter_edit)
        self.model = QFileSystemModel(self)
        self.model.setFilter(QDir.Filter.AllDirs | QDir.Filter.Files | QDir.Filter.NoDotAndDotDot)
        self.model.setNameFilters(["*.wav", "*.mp3", "*.WAV", "*.MP3"])
        self.model.setNameFilterDisables(False)
        home = str(Path.home())
        self.model.setRootPath(home)
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setRootIndex(self.model.index(home))
        self.tree.setDragEnabled(True)
        self.tree.setSelectionMode(QTreeView.SelectionMode.SingleSelection)
        for col in range(1, 4):
            self.tree.hideColumn(col)
        self.tree.doubleClicked.connect(self._open_file)
        self.filter_edit.textChanged.connect(self._apply_filter)
        layout.addWidget(self.tree)
        self.addTab(page, "Files")

    def _build_samples_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        hint = QLabel("Фразы Мелстроя — перетащи на Track 3")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.samples = SampleList()
        self.samples.setIconSize(QSize(28, 28))
        self.samples.setDragEnabled(True)
        for spec in ensure_phrase_pack():
            item = QListWidgetItem(f"🎙  {spec['title']}")
            item.setData(Qt.ItemDataRole.UserRole, spec["path"])
            item.setToolTip(spec["path"])
            self.samples.addItem(item)
        self.samples.itemDoubleClicked.connect(
            lambda item: self.file_activated.emit(item.data(Qt.ItemDataRole.UserRole))
        )
        layout.addWidget(self.samples)
        self.addTab(page, "Mellstroy Samples")

    def _apply_filter(self, text: str) -> None:
        if text.strip():
            t = text.strip()
            self.model.setNameFilters([f"*{t}*.wav", f"*{t}*.mp3", f"*{t}*.WAV", f"*{t}*.MP3"])
        else:
            self.model.setNameFilters(["*.wav", "*.mp3", "*.WAV", "*.MP3"])

    def _open_file(self, index) -> None:
        path = self.model.filePath(index)
        if Path(path).is_file():
            self.file_activated.emit(path)
