from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from mellstroy_inator.ui.main_window import MainWindow
from mellstroy_inator.ui.theme import THEME_QSS


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    app = QApplication(argv)
    app.setApplicationName("Mellstroy-inator")
    app.setOrganizationName("MellstroyInator")
    app.setStyleSheet(THEME_QSS)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
