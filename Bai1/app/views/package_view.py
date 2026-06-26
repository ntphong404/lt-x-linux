"""
PackageView — Shell Script: Quản lý phần mềm
Ý 1: Gọi auto_install.sh với tham số, hiển thị danh sách package dạng bảng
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

SCRIPT = SHELL_DIR / "auto_install.sh"
TERM   = "background:#010409;color:#93c5fd;font-family:Consolas,monospace;font-size:10pt;border:none;border-radius:6px;padding:6px;"

DEFAULT_PKGS = [
    "vim", "curl", "git", "htop", "net-tools", "tree", "wget",
    "python3", "python3-pip", "build-essential", "gcc", "make",
    "nmap", "zip", "unzip", "tmux", "neofetch", "lsof",
]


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


class PackageView(QWidget):
    def __init__(self):
        super().__init__()
        self._worker  = None
        self._pkgs    = list(DEFAULT_PKGS)
        self._entries = []
        self._build()
        self._load_table()

    def _build(self):
        lo = QVBoxLayout(self); lo.setSpacing(6); lo.setContentsMargins(8, 8, 8, 8)
        sp = QSplitter(Qt.Orientation.Vertical)

        # ── Trên: bảng package ───────────────────────────────────────────
        top = QWidget(); tlo = QVBoxLayout(top)
        tlo.setContentsMargins(0, 0, 0, 0); tlo.setSpacing(4)

        th = QHBoxLayout()
        th.addWidget(section_label("  DANH SÁCH PACKAGE"))
        self.pkg_st = QLabel()
        self.pkg_st.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        ref_b = btn("⟳", None, 40); ref_b.clicked.connect(self._load_table)

        # Tìm kiếm nhanh trong bảng
        self.filter_inp = QLineEdit()
        self.filter_inp.setPlaceholderText("Lọc tên package...")
        self.filter_inp.setFixedWidth(160)
        self.filter_inp.textChanged.connect(self._filter_table)

        th.addWidget(self.pkg_st); th.addStretch()
        th.addWidget(self.filter_inp); th.addWidget(ref_b)
        tlo.addLayout(th)

        self.table = make_table(
            ["Package", "Trạng thái", "Phiên bản", "Mô tả"],
            [150, 90, 180, 0], stretch_col=3)
        tlo.addWidget(self.table)
        sp.addWidget(top)

        # ── Giữa: nút thao tác ───────────────────────────────────────────
        mid = QWidget(); mlo = QVBoxLayout(mid)
        mlo.setContentsMargins(0, 0, 0, 4); mlo.setSpacing(4)
        mlo.addWidget(section_label("  THAO TÁC  —  auto_install.sh  (1_shell/)"))

        desc = QLabel("apt install / remove --purge / update / upgrade / apt-cache search / apt show")
        desc.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        mlo.addWidget(desc)

        rh1 = QHBoxLayout(); rh1.setSpacing(4)
        for label, fn, color in [
            ("➕ Cài package đã chọn",   self._install_sel,  "#003d00"),
            ("🗑  Gỡ package đã chọn",   self._remove_sel,   "#3d0000"),
            ("📊 Chi tiết (apt show)",   self._info_sel,     None),
            ("📦 apt update",            self._update,       None),
            ("⬆  apt upgrade",           self._upgrade,      None),
            ("📋 Xem log",               self._view_log,     None),
        ]:
            b = btn(label, color); b.clicked.connect(fn); rh1.addWidget(b)
        rh1.addStretch(); mlo.addLayout(rh1)

        # Cài / Tìm tự do
        rh2 = QHBoxLayout(); rh2.setSpacing(6)
        self.pkg_inp = QLineEdit()
        self.pkg_inp.setPlaceholderText("Tên package  vd: vim  hoặc  python3-dev")
        self.pkg_inp.returnPressed.connect(self._install_typed)
        inst_b  = btn("➕ Cài",        "#003d00", 70);  inst_b.clicked.connect(self._install_typed)
        srch_b  = btn("🔍 Tìm kiếm",  None,       100); srch_b.clicked.connect(self._search)
        rh2.addWidget(QLabel("Package:")); rh2.addWidget(self.pkg_inp)
        rh2.addWidget(inst_b); rh2.addWidget(srch_b); rh2.addStretch()
        mlo.addLayout(rh2)
        sp.addWidget(mid)

        # ── Dưới: log ────────────────────────────────────────────────────
        bot = QWidget(); blo = QVBoxLayout(bot)
        blo.setContentsMargins(0, 0, 0, 0); blo.setSpacing(2)

        lh = QHBoxLayout()
        lh.addWidget(section_label("  SHELL LOG"))
        self.sh_st = QLabel()
        self.sh_st.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        clr_b = btn("Clear", None, 60); clr_b.clicked.connect(lambda: self.log.clear())
        lh.addWidget(self.sh_st); lh.addStretch(); lh.addWidget(clr_b)
        blo.addLayout(lh)

        self.log = QTextEdit(); self.log.setReadOnly(True)
        self.log.setStyleSheet(TERM); self.log.setFont(QFont("Consolas", 10))
        blo.addWidget(self.log)
        sp.addWidget(bot)

        sp.setSizes([280, 130, 240])
        lo.addWidget(sp)

    # ── Load bảng package ─────────────────────────────────────────────────
    def _load_table(self):
        self.pkg_st.setText("loading...")
        self._entries = []

        for pkg in self._pkgs:
            # Kiểm tra có cài chưa qua dpkg -l
            result = subprocess.run(["dpkg", "-l", pkg],
                                    capture_output=True, text=True)
            installed = any(ln.startswith("ii") for ln in result.stdout.splitlines())

            version = "-"; desc = "-"
            if installed:
                try:
                    version = subprocess.check_output(
                        ["dpkg-query", "-W", "-f=${Version}", pkg],
                        stderr=subprocess.DEVNULL, text=True).strip()
                    desc = subprocess.check_output(
                        ["dpkg-query", "-W", "-f=${binary:Summary}", pkg],
                        stderr=subprocess.DEVNULL, text=True).strip()[:60]
                except Exception:
                    pass

            status = "ii" if installed else "not-installed"
            self._entries.append((pkg, status, version, desc))

        self._render_table(self._entries)

    def _render_table(self, entries):
        self.table.setRowCount(len(entries))
        inst = 0
        for i, (pkg, status, version, desc) in enumerate(entries):
            installed = status in ("ii", "i")
            if installed: inst += 1
            sc = GREEN if installed else MUTED
            self.table.setItem(i, 0, cell(pkg,     ACCENT if installed else TEXT))
            self.table.setItem(i, 1, cell("✔ Đã cài" if installed else "✘ Chưa cài", sc))
            self.table.setItem(i, 2, cell(version,  MUTED))
            self.table.setItem(i, 3, cell(desc,     MUTED))
        self.pkg_st.setText(f"{inst}/{len(entries)} đã cài")

    def _filter_table(self, text):
        text = text.lower()
        filtered = [(p, s, v, d) for p, s, v, d in self._entries if text in p.lower()]
        self._render_table(filtered)

    # ── Chạy script ──────────────────────────────────────────────────────
    def _sh(self, args):
        if self._worker and self._worker.isRunning():
            self.log.append("[!] Đang chạy, chờ..."); return
        self.log.append(f'\n<span style="color:#f97316;">$ bash auto_install.sh {" ".join(args)}</span>')
        self.sh_st.setText("● running")
        self.sh_st.setStyleSheet(f"color:{GREEN};background:transparent;font-size:9pt;")
        self._worker = _Worker(list(args))
        self._worker.line.connect(self.log.append)
        self._worker.done.connect(self._done)
        self._worker.start()

    def _done(self, code):
        self.sh_st.setText(f"○ exit {code}")
        self.sh_st.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        QTimer.singleShot(500, self._load_table)

    # ── Lấy package đang chọn ────────────────────────────────────────────
    def _selected_pkg(self):
        row = self.table.currentRow()
        it  = self.table.item(row, 0) if row >= 0 else None
        return it.text() if it else None

    # ── Actions ──────────────────────────────────────────────────────────
    def _install_sel(self):
        pkg = self._selected_pkg()
        if not pkg: self.log.append("[!] Chọn 1 package trong bảng."); return
        self._sh(["install", pkg])

    def _remove_sel(self):
        pkg = self._selected_pkg()
        if not pkg: self.log.append("[!] Chọn 1 package trong bảng."); return
        r = QMessageBox.question(self, "Gỡ package", f"Gỡ bỏ '{pkg}'?",
                                 QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if r == QMessageBox.StandardButton.Yes:
            self._sh(["remove", pkg])

    def _info_sel(self):
        pkg = self._selected_pkg()
        if not pkg: self.log.append("[!] Chọn 1 package trong bảng."); return
        self._sh(["info", pkg])

    def _update(self):  self._sh(["update"])
    def _upgrade(self): self._sh(["upgrade"])
    def _view_log(self): self._sh(["log"])

    def _install_typed(self):
        pkg = self.pkg_inp.text().strip()
        if not pkg: return
        if pkg not in self._pkgs:
            self._pkgs.append(pkg)
        self._sh(["install", pkg])
        self.pkg_inp.clear()

    def _search(self):
        kw = self.pkg_inp.text().strip()
        if not kw:
            kw, ok = QInputDialog.getText(self, "Tìm kiếm", "Từ khóa:")
            if not ok or not kw.strip(): return
        self._sh(["search", kw.strip()])
