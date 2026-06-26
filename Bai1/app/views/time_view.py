"""
TimeView — Shell Script: Thời gian hệ thống
Ý 1: Gọi system_time.sh với tham số, log output ra terminal
"""
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QInputDialog,
)
from PyQt6.QtCore import QTimer, QThread
from PyQt6.QtCore import pyqtSignal as Signal
from PyQt6.QtGui import QFont

from common import SHELL_DIR, MUTED, GREEN, btn, section_label

SCRIPT = SHELL_DIR / "system_time.sh"
TERM   = "background:#010409;color:#93c5fd;font-family:Consolas,monospace;font-size:10pt;border:none;border-radius:6px;padding:6px;"


class _Worker(QThread):
    line = Signal(str)
    done = Signal(int)
    def __init__(self, args):
        super().__init__(); self.args = args
    def run(self):
        try:
            p = subprocess.Popen(["bash", str(SCRIPT)] + self.args,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for ln in p.stdout: self.line.emit(ln.rstrip())
            self.done.emit(p.wait())
        except Exception as e:
            self.line.emit(str(e)); self.done.emit(1)


class TimeView(QWidget):
    def __init__(self):
        super().__init__()
        self._worker = None
        self._build()

    def _build(self):
        lo = QVBoxLayout(self); lo.setSpacing(6); lo.setContentsMargins(8, 8, 8, 8)
        lo.addWidget(section_label("  THỜI GIAN HỆ THỐNG  —  system_time.sh  (1_shell/)"))

        desc = QLabel(
            "timedatectl status  —  xem thời gian  │  "
            "set-timezone Asia/Ho_Chi_Minh  │  "
            "set-ntp true  —  bật NTP  │  timesync-status  —  trạng thái đồng bộ"
        )
        desc.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        lo.addWidget(desc)

        for row_defs in [
            [("🕐 Xem thời gian",      self._view,         None),
             ("🌏 Đặt timezone VN",    self._set_tz,       None),
             ("🔄 Bật NTP tự động",    self._enable_ntp,   None),
             ("✏  Đặt giờ thủ công",   self._set_time,     None)],
            [("📋 Danh sách timezone", self._list_tz,      None),
             ("⚡ Đồng bộ NTP ngay",   self._sync_now,     None),
             ("📊 Trạng thái NTP",     self._ntp_status,   None)],
        ]:
            rh = QHBoxLayout(); rh.setSpacing(4)
            for label, fn, color in row_defs:
                b = btn(label, color); b.clicked.connect(fn); rh.addWidget(b)
            rh.addStretch()
            lo.addLayout(rh)

        ch = QHBoxLayout()
        self.st = QLabel()
        self.st.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        clr = btn("Clear", None, 60); clr.clicked.connect(lambda: self.term.clear())
        ch.addWidget(self.st); ch.addStretch(); ch.addWidget(clr)
        lo.addLayout(ch)

        self.term = QTextEdit(); self.term.setReadOnly(True)
        self.term.setStyleSheet(TERM); self.term.setFont(QFont("Consolas", 10))
        lo.addWidget(self.term)

    def _sh(self, args):
        if self._worker and self._worker.isRunning():
            self.term.append("[!] Đang chạy, chờ..."); return
        self.term.append(f'\n<span style="color:#f97316;">$ bash system_time.sh {" ".join(args)}</span>')
        self.st.setText("● running")
        self.st.setStyleSheet(f"color:{GREEN};background:transparent;font-size:9pt;")
        self._worker = _Worker(list(args))
        self._worker.line.connect(self.term.append)
        self._worker.done.connect(self._done)
        self._worker.start()

    def _done(self, code):
        self.st.setText(f"○ exit {code}")
        self.st.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")

    def _view(self):        self._sh(["view"])
    def _set_tz(self):      self._sh(["set-timezone", "Asia/Ho_Chi_Minh"])
    def _enable_ntp(self):  self._sh(["enable-ntp"])
    def _list_tz(self):     self._sh(["list-timezones"])
    def _sync_now(self):    self._sh(["sync-now"])
    def _ntp_status(self):  self._sh(["ntp-status"])

    def _set_time(self):
        val, ok = QInputDialog.getText(self, "Đặt thời gian", "Nhập (YYYY-MM-DD HH:MM:SS):")
        if ok and val.strip():
            self._sh(["set-time", val.strip()])
