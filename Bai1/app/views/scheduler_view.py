"""
SchedulerView — Shell Script: Lập lịch tác vụ
Ý 1: Gọi task_scheduler.sh với tham số, hiển thị crontab + log
"""
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QLabel, QTextEdit, QLineEdit, QInputDialog, QMessageBox,
)
from PyQt6.QtCore import Qt, QTimer, QThread
from PyQt6.QtCore import pyqtSignal as Signal
from PyQt6.QtGui import QFont

from common import (SHELL_DIR, ACCENT, MUTED, TEXT, GREEN, RED, ORANGE,
                    make_table, cell, btn, section_label)

SCRIPT = SHELL_DIR / "task_scheduler.sh"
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


class SchedulerView(QWidget):
    def __init__(self):
        super().__init__()
        self._worker = None
        self._build()
        self._refresh_cron()

    def _build(self):
        lo = QVBoxLayout(self); lo.setSpacing(6); lo.setContentsMargins(8, 8, 8, 8)
        sp = QSplitter(Qt.Orientation.Vertical)

        # ── Trên: bảng crontab ───────────────────────────────────────────
        top = QWidget(); tlo = QVBoxLayout(top)
        tlo.setContentsMargins(0, 0, 0, 0); tlo.setSpacing(4)

        th = QHBoxLayout()
        th.addWidget(section_label("  CRONTAB HIỆN TẠI"))
        ref_b = btn("⟳", None, 40); ref_b.clicked.connect(self._refresh_cron)
        self.cron_st = QLabel()
        self.cron_st.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        th.addWidget(self.cron_st); th.addStretch(); th.addWidget(ref_b)
        tlo.addLayout(th)

        self.cron_table = make_table(
            ["Schedule", "Script / Lệnh"],
            [160, 0], stretch_col=1)
        tlo.addWidget(self.cron_table)
        sp.addWidget(top)

        # ── Giữa: nút thao tác ───────────────────────────────────────────
        mid = QWidget(); mlo = QVBoxLayout(mid)
        mlo.setContentsMargins(0, 0, 0, 0); mlo.setSpacing(4)
        mlo.addWidget(section_label("  THAO TÁC  —  task_scheduler.sh  (1_shell/)"))

        desc = QLabel(
            "crontab -l / -e  —  xem và chỉnh crontab  │  "
            "*/5 * * * *  —  mỗi 5 phút  │  0 2 * * *  —  2h sáng mỗi ngày"
        )
        desc.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        mlo.addWidget(desc)

        # Hàng 1: nút demo + tiện ích
        rh1 = QHBoxLayout(); rh1.setSpacing(4)
        for label, fn, color in [
            ("📋 Xem crontab",         self._view,        None),
            ("⏱  Demo: disk/5min",     self._add_disk,    None),
            ("▶ Chạy thử task ngay",  self._run_now,     None),
            ("📊 Cú pháp cron",        self._explain,     None),
            ("🔧 Systemd timers",      self._timers,      None),
            ("🗑  Xóa job đã chọn",    self._remove_sel,  "#3d0000"),
            ("💣 Xóa tất cả",          self._clear_all,   "#3d0000"),
        ]:
            b = btn(label, color); b.clicked.connect(fn); rh1.addWidget(b)
        rh1.addStretch(); mlo.addLayout(rh1)

        # Hàng 2: tạo cron tự do
        mlo.addWidget(section_label("  TẠO CRON JOB TỰ DO"))
        rh2 = QHBoxLayout(); rh2.setSpacing(6)
        self.sched_inp = QLineEdit(); self.sched_inp.setPlaceholderText("Schedule  vd: */5 * * * *  hoặc  0 2 * * *")
        self.sched_inp.setFixedWidth(240)
        self.cmd_inp   = QLineEdit(); self.cmd_inp.setPlaceholderText("Lệnh thực thi  vd: /tmp/check_disk.sh")
        add_b = btn("➕ Thêm cron job", "#003d00")
        add_b.clicked.connect(self._add_custom)
        self.sched_inp.returnPressed.connect(self._add_custom)
        self.cmd_inp.returnPressed.connect(self._add_custom)
        rh2.addWidget(QLabel("Schedule:")); rh2.addWidget(self.sched_inp)
        rh2.addWidget(QLabel("Lệnh:")); rh2.addWidget(self.cmd_inp)
        rh2.addWidget(add_b); rh2.addStretch()
        mlo.addLayout(rh2)

        sp.addWidget(mid)

        # ── Dưới: log ────────────────────────────────────────────────────
        bot = QWidget(); blo = QVBoxLayout(bot)
        blo.setContentsMargins(0, 0, 0, 0); blo.setSpacing(2)

        lh = QHBoxLayout()
        lh.addWidget(section_label("  SHELL LOG  —  lệnh đang thực thi"))
        self.sh_st = QLabel()
        self.sh_st.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        clr_b = btn("Clear", None, 60); clr_b.clicked.connect(lambda: self.log.clear())
        lh.addWidget(self.sh_st); lh.addStretch(); lh.addWidget(clr_b)
        blo.addLayout(lh)

        self.log = QTextEdit(); self.log.setReadOnly(True)
        self.log.setStyleSheet(TERM); self.log.setFont(QFont("Consolas", 10))
        blo.addWidget(self.log)
        sp.addWidget(bot)

        sp.setSizes([200, 150, 280])
        lo.addWidget(sp)

    # ── Refresh crontab table ─────────────────────────────────────────────
    def _refresh_cron(self):
        try:
            out = subprocess.check_output(["crontab", "-l"], stderr=subprocess.DEVNULL, text=True)
            lines = [l for l in out.strip().splitlines() if l.strip() and not l.startswith("#")]
        except subprocess.CalledProcessError:
            lines = []

        self.cron_table.setRowCount(len(lines))
        self.cron_st.setText(f"{len(lines)} job(s)")
        for i, ln in enumerate(lines):
            parts = ln.split(None, 5)
            if len(parts) >= 6:
                schedule = " ".join(parts[:5])
                command  = parts[5]
            else:
                schedule = ln; command = ""
            self.cron_table.setItem(i, 0, cell(schedule, ORANGE))
            self.cron_table.setItem(i, 1, cell(command,  TEXT))

    # ── Chạy script ──────────────────────────────────────────────────────
    def _sh(self, args):
        if self._worker and self._worker.isRunning():
            self.log.append("[!] Đang chạy, chờ..."); return
        self.log.append(f'\n<span style="color:#f97316;">$ bash task_scheduler.sh {" ".join(args)}</span>')
        self.sh_st.setText("● running")
        self.sh_st.setStyleSheet(f"color:{GREEN};background:transparent;font-size:9pt;")
        self._worker = _Worker(list(args))
        self._worker.line.connect(self.log.append)
        self._worker.done.connect(self._done)
        self._worker.start()

    def _done(self, code):
        self.sh_st.setText(f"○ exit {code}")
        self.sh_st.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        QTimer.singleShot(400, self._refresh_cron)

    # ── Actions ──────────────────────────────────────────────────────────
    def _view(self):     self._sh(["view"])
    def _add_disk(self): self._sh(["add-disk"])
    def _run_now(self):  self._sh(["run-now"])
    def _explain(self):  self._sh(["explain"])
    def _timers(self):   self._sh(["timers"])

    def _add_custom(self):
        sched = self.sched_inp.text().strip()
        cmd   = self.cmd_inp.text().strip()
        if not sched or not cmd:
            self.log.append("[!] Nhập cả Schedule và Lệnh."); return
        self._sh(["add-custom", sched, cmd])
        self.sched_inp.clear(); self.cmd_inp.clear()

    def _remove_sel(self):
        row = self.cron_table.currentRow()
        it  = self.cron_table.item(row, 1) if row >= 0 else None
        if not it:
            self.log.append("[!] Chọn 1 cron job trong bảng trước."); return
        cmd = it.text().strip()
        # Lấy phần script path làm pattern
        pattern = cmd.split()[0] if cmd else ""
        reply = QMessageBox.question(self, "Xóa cron job",
                                     f"Xóa job:\n{cmd}",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self._sh(["remove", pattern])

    def _clear_all(self):
        reply = QMessageBox.question(self, "Xóa tất cả",
                                     "Xóa TẤT CẢ cron jobs?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self._sh(["clear"])
