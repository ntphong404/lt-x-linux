"""
SYSMOD — System Monitor
Entry point

Sidebar 3 nhóm:
  SHELL SCRIPT   → Quản lý File / Lập lịch / Thời gian / Phần mềm
  LẬP TRÌNH C   → Tiến trình / File I/O / Socket & Network
  KERNEL MODULE  → sysinfo_mod
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QHBoxLayout, QVBoxLayout, QFrame, QLabel,
    QPushButton, QStackedWidget,
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor, QPalette

from common import PROC_DIR, ACCENT, BG, CARD, SURFACE, TEXT, MUTED, GREEN, GLOBAL_STYLE

from views.file_view      import FileView
from views.scheduler_view import SchedulerView
from views.time_view      import TimeView
from views.package_view   import PackageView
from views.c_process_view import CProcessView
from views.c_fileio_view  import CFileIOView
from views.c_socket_view  import CSocketView
from views.module_view    import ModuleView

NAV_GROUPS = [
    {
        "title": "SHELL SCRIPT",
        "color": "#f97316",
        "items": [
            ("📁", "Quản lý File",    FileView),
            ("🕐", "Lập lịch",        SchedulerView),
            ("⏱ ", "Thời gian",       TimeView),
            ("📦", "Phần mềm",        PackageView),
        ],
    },
    {
        "title": "LẬP TRÌNH C",
        "color": "#4a9eff",
        "items": [
            ("⚙ ", "Tiến trình",       CProcessView),
            ("📄", "File I/O",         CFileIOView),
            ("🌐", "Socket & Network", CSocketView),
        ],
    },
    {
        "title": "KERNEL MODULE",
        "color": "#3fb950",
        "items": [
            ("🧩", "sysinfo_mod",      ModuleView),
        ],
    },
]

NAV_BTN_STYLE = f"""
QPushButton {{
    background: transparent; color: {MUTED};
    border: none; border-radius: 6px;
    padding: 8px 10px 8px 28px;
    text-align: left; font-size: 10pt;
}}
QPushButton:hover {{ background: {SURFACE}; color: {TEXT}; }}
QPushButton:checked {{
    background: #1f6feb22; color: {ACCENT};
    border-left: 3px solid {ACCENT}; padding-left: 25px;
}}
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SYSMOD — System Monitor")
        screen = QApplication.primaryScreen().availableGeometry()
        w = min(1100, screen.width() - 20)
        h = min(820, screen.height() - 60)
        self.resize(w, h)
        self.setMaximumWidth(screen.width())

        root = QWidget(); self.setCentralWidget(root)
        rlo  = QVBoxLayout(root); rlo.setSpacing(0); rlo.setContentsMargins(0, 0, 0, 0)

        # ── Title bar ──────────────────────────────────────────────────────
        tbar = QFrame(); tbar.setFixedHeight(50)
        tbar.setStyleSheet("background:#010409;border-radius:0;border-bottom:1px solid #21262d;")
        tblo = QHBoxLayout(tbar); tblo.setContentsMargins(20, 0, 20, 0)
        logo = QLabel("SYSMOD")
        logo.setFont(QFont("Consolas", 16, QFont.Weight.Bold))
        logo.setStyleSheet(f"color:{ACCENT};background:transparent;letter-spacing:4px;")
        sub = QLabel("  System Monitor  —  Linux Programming")
        sub.setStyleSheet(f"color:{MUTED};background:transparent;")
        self.dot_lbl = QLabel()
        self.dot_lbl.setStyleSheet("background:transparent;font-size:9pt;")
        tblo.addWidget(logo); tblo.addWidget(sub); tblo.addStretch(); tblo.addWidget(self.dot_lbl)
        rlo.addWidget(tbar)

        body = QWidget(); blo = QHBoxLayout(body)
        blo.setSpacing(0); blo.setContentsMargins(0, 0, 0, 0)

        # ── Sidebar ────────────────────────────────────────────────────────
        sb = QFrame(); sb.setFixedWidth(210)
        sb.setStyleSheet("background:#010409;border-radius:0;border-right:1px solid #21262d;")
        sblo = QVBoxLayout(sb); sblo.setSpacing(0); sblo.setContentsMargins(0, 8, 0, 0)

        self.stack     = QStackedWidget()
        self._nav_btns = []
        idx = 0

        for group in NAV_GROUPS:
            # Group header
            gh = QLabel(group["title"])
            gh.setStyleSheet(
                f"color:{group['color']};background:transparent;"
                "font-size:8pt;font-weight:bold;letter-spacing:2px;"
                "padding:10px 12px 3px 14px;")
            sblo.addWidget(gh)

            # Divider line
            div = QFrame(); div.setFixedHeight(1)
            div.setStyleSheet(f"background:{group['color']}44;margin:0 12px 4px 12px;")
            sblo.addWidget(div)

            for icon, label, ViewCls in group["items"]:
                b = QPushButton(f"{icon}  {label}")
                b.setCheckable(True); b.setStyleSheet(NAV_BTN_STYLE)
                b.clicked.connect(lambda _, i=idx: self._switch(i))
                sblo.addWidget(b)
                self._nav_btns.append(b)
                self.stack.addWidget(ViewCls())
                idx += 1

            sblo.addSpacing(6)

        sblo.addStretch()

        # Legend
        leg = QFrame()
        leg.setStyleSheet("border-top:1px solid #21262d;background:transparent;margin-top:4px;")
        ll = QVBoxLayout(leg); ll.setContentsMargins(14, 8, 14, 10); ll.setSpacing(3)
        for txt, col in [("● Shell Script",   "#f97316"),
                         ("● Lập trình C",    "#4a9eff"),
                         ("● Kernel Module",  "#3fb950")]:
            lbl = QLabel(txt)
            lbl.setStyleSheet(f"color:{col};background:transparent;font-size:8pt;border:none;")
            ll.addWidget(lbl)
        sblo.addWidget(leg)

        blo.addWidget(sb); blo.addWidget(self.stack)
        rlo.addWidget(body)

        self._switch(0)
        t = QTimer(); t.timeout.connect(self._update_dot); t.start(3000); self._update_dot()

    def _switch(self, idx):
        for i, b in enumerate(self._nav_btns): b.setChecked(i == idx)
        self.stack.setCurrentIndex(idx)

    def _update_dot(self):
        if PROC_DIR.is_dir():
            self.dot_lbl.setText("● Module loaded")
            self.dot_lbl.setStyleSheet(f"color:{GREEN};background:transparent;font-size:9pt;")
        else:
            self.dot_lbl.setText("○ Module not loaded")
            self.dot_lbl.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")


def main():
    os.environ.setdefault("QT_QPA_PLATFORM", "wayland;xcb")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window,          QColor(BG))
    pal.setColor(QPalette.ColorRole.WindowText,      QColor(TEXT))
    pal.setColor(QPalette.ColorRole.Base,            QColor(CARD))
    pal.setColor(QPalette.ColorRole.AlternateBase,   QColor(SURFACE))
    pal.setColor(QPalette.ColorRole.Text,            QColor(TEXT))
    pal.setColor(QPalette.ColorRole.Button,          QColor(SURFACE))
    pal.setColor(QPalette.ColorRole.ButtonText,      QColor(TEXT))
    pal.setColor(QPalette.ColorRole.Highlight,       QColor("#1f6feb"))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor("white"))
    pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(MUTED))
    app.setPalette(pal); app.setStyleSheet(GLOBAL_STYLE)
    win = MainWindow(); win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
