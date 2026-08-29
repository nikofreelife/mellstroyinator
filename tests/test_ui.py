from __future__ import annotations

import os
import time

import pytest

pytest.importorskip("PyQt6")


def test_main_window_offscreen(tmp_path, monkeypatch):
    monkeypatch.setenv("MELLSTROY_INATOR_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication

    from mellstroy_inator.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication(["mellstroy-test"])
    win = MainWindow()
    win.show()
    app.processEvents()
    assert "Mellstroy-inator" in win.windowTitle()
    assert win.timeline.canvas.session is win.session
    assert abs(win.session.morph.x - 0.5) < 1e-9
    assert abs(win.session.morph.y - 0.5) < 1e-9
    assert win.browser.count() == 2
    win.load_demo()
    for _ in range(120):
        app.processEvents()
        if win.session.stems_ready:
            break
        time.sleep(0.05)
    if win._stem_worker is not None:
        win._stem_worker.wait(20000)
        app.processEvents()
    assert win.session.song_path
    assert win.session.stems_ready
    tracks = {c.track for c in win.session.clips}
    assert 0 in tracks and 1 in tracks
    win.close()
