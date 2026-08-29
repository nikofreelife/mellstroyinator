THEME_QSS = """
QWidget {
    background: #0e1016;
    color: #e8eaed;
    font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif;
    font-size: 13px;
}
QMainWindow, QDialog {
    background: #0e1016;
}
QMenuBar {
    background: #12141c;
    color: #cfd3dc;
    border-bottom: 1px solid #232636;
}
QMenuBar::item:selected { background: #1d2230; }
QMenu {
    background: #161821;
    border: 1px solid #2a2f3e;
}
QMenu::item:selected { background: #2a3148; }
QSplitter::handle { background: #1a1d27; width: 2px; height: 2px; }
QScrollArea { border: none; }
QTabWidget::pane {
    border: 1px solid #232636;
    background: #12141c;
}
QTabBar::tab {
    background: #161821;
    color: #9aa3b5;
    padding: 8px 16px;
    border: 1px solid #232636;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}
QTabBar::tab:selected {
    background: #1c2233;
    color: #3de0c6;
}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background: #1a1d27;
    border: 1px solid #2c3142;
    border-radius: 6px;
    padding: 4px 8px;
    color: #e8eaed;
}
QPushButton {
    background: #1c2233;
    border: 1px solid #2c3550;
    border-radius: 8px;
    padding: 7px 14px;
    color: #e8eaed;
}
QPushButton:hover { background: #243049; border-color: #3de0c6; }
QPushButton:pressed { background: #1a2438; }
QPushButton#primary {
    background: #ff4d8d;
    border: none;
    color: white;
    font-weight: 700;
}
QPushButton#primary:hover { background: #ff6ea3; }
QPushButton#accent {
    background: #3de0c6;
    color: #0b1220;
    border: none;
    font-weight: 700;
}
QPushButton#accent:hover { background: #62f0d8; }
QPushButton#tool[checked="true"] {
    background: #3de0c6;
    color: #0b1220;
    border: none;
}
QListWidget, QTreeView {
    background: #12141c;
    border: 1px solid #232636;
    alternate-background-color: #151823;
}
QListWidget::item { padding: 8px; border-radius: 6px; }
QListWidget::item:selected { background: #243049; color: #3de0c6; }
QTreeView::item:selected { background: #243049; color: #3de0c6; }
QHeaderView::section {
    background: #161821;
    color: #9aa3b5;
    border: none;
    padding: 6px;
}
QStatusBar { background: #12141c; color: #9aa3b5; }
QSlider::groove:horizontal {
    height: 4px;
    background: #2a2f3e;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 12px;
    height: 12px;
    margin: -4px 0;
    border-radius: 6px;
    background: #3de0c6;
}
QSlider::groove:vertical {
    width: 6px;
    background: #2a2f3e;
    border-radius: 3px;
}
QSlider::handle:vertical {
    height: 14px;
    width: 14px;
    margin: 0 -4px;
    border-radius: 7px;
    background: #ff4d8d;
}
QLabel#logo {
    color: #ffffff;
    font-size: 18px;
    font-weight: 800;
    letter-spacing: 0.4px;
}
QLabel#hint { color: #8b93a7; font-size: 11px; }
QProgressBar {
    background: #1a1d27;
    border: 1px solid #2c3142;
    border-radius: 6px;
    text-align: center;
    height: 14px;
}
QProgressBar::chunk { background: #3de0c6; border-radius: 5px; }
"""

TRACK_COLORS = ("#3de0c6", "#f5c542", "#ff4d8d")
BG = "#0e1016"
PANEL = "#12141c"
LANE = ("#12201f", "#201c12", "#241018")
