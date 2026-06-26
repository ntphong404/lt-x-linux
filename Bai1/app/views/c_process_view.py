"""
CProcessView — Lập trình C: Quản lý tiến trình
Ý 2: Dùng process_mgr.c (kill() syscall, đọc /proc/<pid>/status)

Layout:
  Trên: Danh sách tiến trình (live) + Kill / Chi tiết
  Dưới: Tạo tiến trình mới (fork+exec) + syscall log
"""
import os
import shlex
import subprocess
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel,
    QTextEdit, QMessageBox, QLineEdit, QComboBox,
)
from PyQt6.QtCore import Qt, QTimer, QThread
from PyQt6.QtCore import pyqtSignal as Signal
from PyQt6.QtGui import QFont

from common import (PROC_DIR, C_DIR, ACCENT, GREEN, RED, ORANGE, MUTED, TEXT, PURPLE,
                    STATE_COLOR, make_table, cell, btn, section_label, Worker, run)

TERM = "background:#010409;color:#93c5fd;font-family:Consolas,monospace;font-size:10pt;border:none;border-radius:6px;padding:6px;"

SIG_MAP = {"SIGTERM (15)": 15, "SIGKILL (9)": 9,
           "SIGINT (2)": 2, "SIGSTOP (19)": 19, "SIGCONT (18)": 18}

QUICK_CMDS = ["ls -lh /tmp", "ps aux", "sleep 5", "ping -c 3 127.0.0.1",
              "cat /proc/version", "df -h"]


class _SpawnWorker(Worker):
    pid_ready = Signal(int)
    done      = Signal(int, int)

    def run(self):
        try:
            proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True)
            self._pid = proc.pid
            self.pid_ready.emit(proc.pid)
            for ln in proc.stdout: self.line.emit(ln.rstrip())
            code = proc.wait()
            self.done.emit(code, self._pid)
        except FileNotFoundError:
            self.line.emit(f"[!] Không tìm thấy lệnh: {self.cmd[0]}")
            self.done.emit(1, -1)
        except Exception as e:
            self.line.emit(f"[!] {e}"); self.done.emit(1, -1)


class _OneShotWorker(QThread):
    """Chạy process_mgr <args>, emit từng dòng ra log."""
    line = Signal(str)
    done = Signal(int)
    def __init__(self, args):
        super().__init__(); self.args = args
    def run(self):
        try:
            p = subprocess.Popen([str(C_DIR / "process_mgr")] + self.args,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for ln in p.stdout: self.line.emit(ln.rstrip())
            self.done.emit(p.wait())
        except Exception as e:
            self.line.emit(f"[!] {e}"); self.done.emit(1)


class CProcessView(QWidget):
    def __init__(self):
        super().__init__()
        self._rows       = []
        self._log_worker = None
        self._mgr_worker = None
        self._timer = QTimer(); self._timer.timeout.connect(self._refresh)
        self._build_ui()
        self._refresh()
        self._timer.start(3000)

    def _build_ui(self):
        lo = QVBoxLayout(self); lo.setSpacing(6); lo.setContentsMargins(8, 8, 8, 8)
        sp = QSplitter(Qt.Orientation.Vertical)

        # ── Trên: danh sách tiến trình ───────────────────────────────────
        top = QWidget(); tlo = QVBoxLayout(top)
        tlo.setContentsMargins(0, 0, 0, 0); tlo.setSpacing(4)
        tlo.addWidget(section_label("  DANH SÁCH TIẾN TRÌNH  (live · 3s)"))

        th = QHBoxLayout(); th.setSpacing(6)
        self.search = QLineEdit()
        self.search.setPlaceholderText("🔍 Lọc theo tên hoặc PID...")
        self.search.setFixedWidth(220)
        self.search.textChanged.connect(self._filter)

        self.src_lbl = QLabel()
        self.src_lbl.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        self.cnt_lbl = QLabel()
        self.cnt_lbl.setStyleSheet(f"color:{MUTED};background:transparent;")
        ref_b = btn("⟳", None, 40); ref_b.clicked.connect(self._refresh)

        self.sig_cb = QComboBox()
        for s in SIG_MAP: self.sig_cb.addItem(s)
        self.sig_cb.setFixedWidth(150)

        kill_b = btn("✕ Kill",      "#3d0000", 90); kill_b.clicked.connect(self._kill)
        det_b  = btn("🔍 Chi tiết", None,     110); det_b.clicked.connect(
            lambda: self._info(self.proc_table.currentRow()))

        th.addWidget(self.search)
        th.addWidget(self.src_lbl); th.addWidget(self.cnt_lbl); th.addStretch()
        th.addWidget(QLabel("Signal:")); th.addWidget(self.sig_cb)
        th.addWidget(kill_b); th.addWidget(det_b); th.addWidget(ref_b)
        tlo.addLayout(th)

        self.proc_table = make_table(
            ["PID", "PPID", "Tên tiến trình", "State", "VSize (KB)"],
            [80, 80, 0, 80, 120], stretch_col=2)
        self.proc_table.cellDoubleClicked.connect(lambda r, _: self._info(r))
        tlo.addWidget(self.proc_table)
        sp.addWidget(top)

        # ── Dưới: Tạo tiến trình + syscall log ───────────────────────────
        bot = QWidget(); blo = QVBoxLayout(bot)
        blo.setContentsMargins(0, 0, 0, 0); blo.setSpacing(4)
        blo.addWidget(section_label("  TẠO TIẾN TRÌNH MỚI  (fork + exec)"))

        guide = QLabel(
            "fork()  → kernel sao chép tiến trình cha, tạo PID mới\n"
            "exec()  → tiến trình con nạp chương trình mới\n"
            "kill()  → gửi signal đến tiến trình (qua process_mgr.c)\n"
            "open()+read()  → đọc /proc/<pid>/status (qua process_mgr.c)"
        )
        guide.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        blo.addWidget(guide)

        inp_row = QHBoxLayout(); inp_row.setSpacing(6)
        self.cmd_input = QLineEdit()
        self.cmd_input.setPlaceholderText("Nhập lệnh...  vd: ls -lh /tmp")
        self.cmd_input.returnPressed.connect(self._spawn)
        spawn_b = btn("▶ Tạo tiến trình (fork+exec)", "#003d00")
        spawn_b.clicked.connect(self._spawn)
        clr_b = btn("Clear log", None, 90); clr_b.clicked.connect(lambda: self.log.clear())
        inp_row.addWidget(self.cmd_input); inp_row.addWidget(spawn_b); inp_row.addWidget(clr_b)
        blo.addLayout(inp_row)

        qh = QHBoxLayout(); qh.setSpacing(4); qh.addWidget(QLabel("Nhanh:"))
        for cmd in QUICK_CMDS:
            b = btn(cmd); b.setFixedHeight(26)
            b.clicked.connect(lambda _, c=cmd: self._quick_run(c))
            qh.addWidget(b)
        qh.addStretch(); blo.addLayout(qh)

        self.log = QTextEdit(); self.log.setReadOnly(True)
        self.log.setStyleSheet(TERM); self.log.setFont(QFont("Consolas", 10))
        blo.addWidget(self.log)
        sp.addWidget(bot)

        sp.setSizes([420, 280])
        lo.addWidget(sp)

    # ── Process list ─────────────────────────────────────────────────────
    def _refresh(self):
        procs = []
        if PROC_DIR.is_dir():
            self.src_lbl.setText("● kernel module")
            self.src_lbl.setStyleSheet(f"color:{GREEN};background:transparent;font-size:9pt;")
            try:
                for ln in (PROC_DIR / "processes").read_text().strip().splitlines():
                    p = ln.split()
                    if len(p) >= 5 and p[0].isdigit():
                        procs.append(tuple(p[:5]))
            except Exception: pass
        if not procs:
            self.src_lbl.setText("● /proc scan")
            self.src_lbl.setStyleSheet(f"color:{ORANGE};background:transparent;font-size:9pt;")
            try:
                import glob
                for d in sorted(glob.glob("/proc/[0-9]*"), key=lambda x: int(x.split("/")[-1])):
                    try:
                        pid  = d.split("/")[-1]
                        stat = open(f"{d}/stat").read().split()
                        name = open(f"{d}/comm").read().strip()
                        ppid = stat[3]
                        st   = stat[2]
                        vm   = str(int(stat[22]) // 1024) if len(stat) > 22 else "0"
                        procs.append((pid, ppid, name, st, vm))
                    except Exception: pass
            except Exception: pass
        self._rows = procs
        self.cnt_lbl.setText(f"  {len(procs)} tiến trình")
        self._filter(self.search.text())

    def _filter(self, text):
        kw = text.strip().lower()
        rows = [r for r in self._rows if not kw or kw in r[2].lower() or kw in r[0]]
        self.proc_table.setRowCount(len(rows))
        R = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        C = Qt.AlignmentFlag.AlignCenter
        for i, (pid, ppid, name, st, vs) in enumerate(rows):
            self.proc_table.setItem(i, 0, cell(pid,  MUTED, R))
            self.proc_table.setItem(i, 1, cell(ppid, MUTED, R))
            self.proc_table.setItem(i, 2, cell(name, TEXT))
            self.proc_table.setItem(i, 3, cell(st,   STATE_COLOR.get(st, TEXT), C))
            self.proc_table.setItem(i, 4, cell(vs,   MUTED, R))

    def _sel_pid(self):
        row = self.proc_table.currentRow()
        it  = self.proc_table.item(row, 0) if row >= 0 else None
        return int(it.text().strip()) if it else None

    # ── Kill / Info qua process_mgr.c ────────────────────────────────────
    def _run_mgr(self, args):
        if self._mgr_worker and self._mgr_worker.isRunning(): return
        exe = C_DIR / "process_mgr"
        if not exe.exists():
            self.log.append("[!] Chưa build process_mgr. Chạy: make"); return
        self.log.append(f'\n<span style="color:#f97316;">$ ./process_mgr {" ".join(str(a) for a in args)}</span>')
        self._mgr_worker = _OneShotWorker([str(a) for a in args])
        self._mgr_worker.line.connect(self.log.append)
        self._mgr_worker.done.connect(lambda _: QTimer.singleShot(400, self._refresh))
        self._mgr_worker.start()

    def _kill(self):
        pid = self._sel_pid()
        if not pid: self.log.append("[!] Chọn 1 tiến trình."); return
        sig_name = self.sig_cb.currentText()
        sig_num  = SIG_MAP[sig_name]
        reply = QMessageBox.question(self, "Xác nhận",
            f"Gửi {sig_name} tới PID {pid}?\n(qua process_mgr.c → kill() syscall)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self._run_mgr(["kill", pid, sig_num])

    def _info(self, row):
        it = self.proc_table.item(row, 0) if row >= 0 else None
        if not it: return
        self._run_mgr(["info", it.text().strip()])

    # ── Fork + exec ───────────────────────────────────────────────────────
    def _quick_run(self, cmd):
        self.cmd_input.setText(cmd); self._spawn()

    def _spawn(self):
        cmd_str = self.cmd_input.text().strip()
        if not cmd_str: return
        try: args = shlex.split(cmd_str)
        except ValueError as e:
            self.log.append(f"[!] {e}"); return

        self.log.append(f"\n{'─'*60}")
        self.log.append(f"$ {cmd_str}")
        self.log.append(f"[syscall] fork()  → kernel sao chép tiến trình cha (PID {os.getpid()})")
        self.log.append(f'[syscall] exec("{args[0]}", {args})  → nạp chương trình mới')

        w = _SpawnWorker(args)
        w.pid_ready.connect(lambda pid: (
            self.log.append(f"[fork+exec OK] PID con = {pid}  |  Đang chạy..."),
            QTimer.singleShot(200, self._refresh),
        ))
        w.line.connect(lambda ln: self.log.append(f"  {ln}"))
        w.done.connect(lambda code, pid: (
            self.log.append(f"[waitpid()] PID {pid} kết thúc  →  exit code = {code}"),
            QTimer.singleShot(500, self._refresh),
        ))
        w.start()
        self._log_worker = w
