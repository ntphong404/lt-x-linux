"""
ModuleView — Tab Kernel Module
Ý 3: Lập trình xây dựng 1 mô-đun nhân và tích hợp vào hệ thống

Module: sysinfo_mod.ko  (~/Documents/Baitaplon/Bai1/3_kernel_module/)
Tạo ra /proc/sysmod/ với 3 entry:
  /proc/sysmod/sysinfo    — thông tin kernel/RAM/CPU
  /proc/sysmod/processes  — danh sách tiến trình từ kernel (for_each_process)
  /proc/sysmod/kill       — ghi PID để kill process (kill_pid + SIGTERM)

Tab này cho phép:
  - Xem trạng thái module (loaded/not loaded)
  - Load / Unload module
  - Đọc /proc/sysmod/sysinfo và /proc/sysmod/processes
  - Xem dmesg log của module
"""
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QFrame, QLabel, QTextEdit, QSplitter,
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

from common import (PROC_DIR, ACCENT, GREEN, RED, MUTED, btn, section_label, run)

KO_PATH = Path(__file__).parent.parent.parent / "3_kernel_module" / "sysinfo_mod.ko"


class ModuleView(QWidget):
    def __init__(self):
        super().__init__(); self._build(); self._load()

    def _build(self):
        lo = QVBoxLayout(self); lo.setSpacing(8); lo.setContentsMargins(16,12,16,12)

        # ── Status card ───────────────────────────────────────────────────
        card = QFrame(); card.setFixedHeight(72)
        cl   = QHBoxLayout(card); cl.setContentsMargins(20,8,20,8)
        self.dot = QLabel("●")
        self.dot.setFont(QFont("Consolas",24,QFont.Weight.Bold))
        self.mod_status = QLabel()
        self.mod_status.setFont(QFont("Consolas",13,QFont.Weight.Bold))
        self.mod_status.setStyleSheet("background:transparent;")
        cl.addWidget(self.dot); cl.addWidget(self.mod_status); cl.addStretch()
        for label, fn in [("⬆ Load",self._load_mod),
                           ("⬇ Unload",self._unload_mod),
                           ("⟳ Refresh",self._load)]:
            b = btn(label); b.clicked.connect(fn); cl.addWidget(b)
        lo.addWidget(card)

        # ── 3 panels ──────────────────────────────────────────────────────
        sp = QSplitter(Qt.Orientation.Vertical)
        panels = [
            ("sysinfo_out", "/proc/sysmod/sysinfo  —  Thông tin kernel, RAM, CPU, hostname"),
            ("proc_out",    "/proc/sysmod/processes  —  Danh sách tiến trình từ kernel (top 20)"),
            ("dmesg_out",   "dmesg  —  Log kernel của sysinfo_mod"),
        ]
        for attr, title in panels:
            w = QWidget(); wl = QVBoxLayout(w); wl.setContentsMargins(0,0,0,0)
            wl.addWidget(section_label(f"  {title}"))
            te = QTextEdit(); te.setReadOnly(True)
            setattr(self, attr, te); wl.addWidget(te)
            sp.addWidget(w)
        lo.addWidget(sp)

    def _load(self):
        loaded = PROC_DIR.is_dir()
        col = GREEN if loaded else RED
        self.dot.setStyleSheet(f"color:{col};background:transparent;")
        self.mod_status.setStyleSheet(f"color:{col};background:transparent;")
        self.mod_status.setText(
            "sysinfo_mod  ●  LOADED  —  /proc/sysmod/ ready"
            if loaded else
            "sysinfo_mod  ○  NOT LOADED"
        )

        if loaded:
            for attr, fname in [("sysinfo_out","sysinfo"),("proc_out","processes")]:
                try:
                    txt = (PROC_DIR/fname).read_text()
                    if fname == "processes":
                        txt = "\n".join(txt.splitlines()[:21])
                    getattr(self, attr).setPlainText(txt)
                except Exception as e:
                    getattr(self, attr).setPlainText(str(e))
        else:
            self.sysinfo_out.setPlainText("(module chưa được nạp — nhấn ⬆ Load)")
            self.proc_out.setPlainText("(module chưa được nạp)")

        # dmesg log
        out  = run(["sudo","dmesg"])
        hits = [l for l in out.splitlines()
                if "sysmod" in l.lower() or "sysinfo_mod" in l.lower()]
        self.dmesg_out.setPlainText(
            "\n".join(hits[-30:]) if hits else "(không có log sysmod trong dmesg)")

    def _load_mod(self):
        ko = str(KO_PATH) if KO_PATH.exists() else "sysinfo_mod.ko"
        run(["sudo","insmod", ko])
        QTimer.singleShot(600, self._load)

    def _unload_mod(self):
        run(["sudo","rmmod","sysinfo_mod"])
        QTimer.singleShot(600, self._load)
