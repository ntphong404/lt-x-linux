"""
CFileIOView — Lập trình C: Quản lý File I/O
Ý 2: open / read / write / lseek / stat / rename / unlink / mkdir / opendir

Layout:
  Trên: file browser (như shell file view) + nút thao tác
  Dưới: C terminal log | text editor (hiện khi Edit)
"""
import datetime
import subprocess
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QFrame, QLabel,
    QTextEdit, QInputDialog, QMessageBox,
)
from PyQt6.QtCore import Qt, QTimer, QThread
from PyQt6.QtCore import pyqtSignal as Signal
from PyQt6.QtGui import QFont

from common import (C_DIR, ACCENT, GREEN, RED, MUTED, TEXT, PURPLE,
                    make_table, cell, btn, section_label,
                    fmt_size, fmt_perm, InteractiveWorker)

DEMO_DIR = Path("/tmp/fileio_demo")
TERM = "background:#010409;color:#93c5fd;font-family:Consolas,monospace;font-size:10pt;border:none;border-radius:6px;padding:6px;"


class CFileIOView(QWidget):
    def __init__(self):
        super().__init__()
        self._worker       = None
        self._write_worker = None
        self._entries      = []
        self._editing      = None
        self._in_content   = False
        self._read_buf     = []
        self._cwd          = DEMO_DIR
        self._history      = []
        DEMO_DIR.mkdir(exist_ok=True)
        self._build()
        self._refresh()

    def _build(self):
        lo = QVBoxLayout(self); lo.setSpacing(6); lo.setContentsMargins(8, 8, 8, 8)

        sp = QSplitter(Qt.Orientation.Vertical)

        # ── Phần trên: browser + actions ──────────────────────────────────
        top = QWidget(); tlo = QVBoxLayout(top)
        tlo.setContentsMargins(0, 0, 0, 0); tlo.setSpacing(4)

        # Toolbar nav
        nav = QFrame(); nav.setObjectName("toolbar")
        navl = QHBoxLayout(nav); navl.setContentsMargins(10, 6, 10, 6)
        for label, fn in [("← Back", self._back), ("↑ Up", self._up), ("⌂ /tmp/fileio_demo", self._home)]:
            b = btn(label); b.clicked.connect(fn); navl.addWidget(b)
        navl.addStretch()
        self.path_lbl = QLabel(str(DEMO_DIR))
        self.path_lbl.setStyleSheet(f"color:{ACCENT};background:transparent;font-weight:bold;")
        ref_b = btn("⟳", None, 40); ref_b.clicked.connect(self._refresh)
        navl.addWidget(self.path_lbl); navl.addWidget(ref_b)
        tlo.addWidget(nav)

        # File table (giống shell file view)
        self.table = make_table(
            ["", "Tên", "Kích thước", "Ngày sửa", "Quyền"],
            [26, 0, 100, 160, 120], stretch_col=1)
        self.table.cellDoubleClicked.connect(self._on_dbl)
        tlo.addWidget(self.table)

        self.file_status = QLabel()
        self.file_status.setStyleSheet(f"color:{MUTED};font-size:9pt;background:transparent;")
        tlo.addWidget(self.file_status)

        # Action buttons
        tlo.addWidget(section_label("  THAO TÁC  (dùng POSIX syscalls — C process)"))
        act = QHBoxLayout(); act.setSpacing(4)
        for label, color, fn in [
            ("▶ Start",     "#003d00", self._start),
            ("■ Stop",      "#3d0000", self._stop_proc),
            ("📄 Create",   None,      self._create_file),
            ("📁 Mkdir",    None,      self._mkdir),
            ("📝 Edit",     "#001529", self._edit_file),
            ("📊 Stat",     None,      self._stat),
            ("✂  Rename",   None,      self._rename),
            ("🗑  Delete",   "#3d0000", self._delete),
            ("📋 List",     None,      self._list),
            ("Clear",       None,      lambda: self.term.clear()),
        ]:
            b = btn(label, color); b.clicked.connect(fn); act.addWidget(b)
            if label in ("▶ Start", "■ Stop"):
                setattr(self, ("start_b" if "Start" in label else "stop_b"), b)
        self.stop_b.setEnabled(False)

        self.st_lbl = QLabel("○ chưa chạy C")
        self.st_lbl.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        act.addWidget(self.st_lbl); act.addStretch()
        tlo.addLayout(act)
        sp.addWidget(top)

        # ── Phần dưới: terminal | editor ──────────────────────────────────
        bot_sp = QSplitter(Qt.Orientation.Horizontal)

        # Terminal C
        term_w = QWidget(); tlo2 = QVBoxLayout(term_w)
        tlo2.setContentsMargins(0, 0, 0, 0); tlo2.setSpacing(2)
        tlo2.addWidget(section_label("  C TERMINAL LOG  — [syscall] output"))
        self.term = QTextEdit(); self.term.setReadOnly(True)
        self.term.setStyleSheet(TERM); self.term.setFont(QFont("Consolas", 10))
        tlo2.addWidget(self.term)
        bot_sp.addWidget(term_w)

        # Text editor
        edit_w = QWidget(); elo = QVBoxLayout(edit_w)
        elo.setContentsMargins(0, 0, 0, 0); elo.setSpacing(2)

        eh = QHBoxLayout()
        self.edit_lbl = QLabel("📝 Chọn file → nhấn Edit")
        self.edit_lbl.setStyleSheet(f"color:{ACCENT};background:transparent;font-weight:bold;font-size:9pt;")
        self.save_b  = btn("💾 Save (write)", "#003d00", 130); self.save_b.clicked.connect(self._save)
        self.close_b = btn("✕",              "#3d0000",  36);  self.close_b.clicked.connect(self._close_editor)
        eh.addWidget(self.edit_lbl); eh.addStretch(); eh.addWidget(self.save_b); eh.addWidget(self.close_b)
        elo.addLayout(eh)

        self.editor = QTextEdit()
        self.editor.setFont(QFont("Consolas", 10))
        self.editor.setPlaceholderText("Chọn file trong bảng trên → nhấn 📝 Edit để mở ở đây...")
        elo.addWidget(self.editor)
        bot_sp.addWidget(edit_w)

        bot_sp.setSizes([500, 400])
        sp.addWidget(bot_sp)

        sp.setSizes([380, 300])
        lo.addWidget(sp)

    # ── Navigation ────────────────────────────────────────────────────────────
    def _nav_to(self, path):
        self._history.append(self._cwd)
        self._cwd = path
        self._send(f"chdir {path}")
        self._refresh()

    def _back(self):
        if self._history:
            self._cwd = self._history.pop()
            self._send(f"chdir {self._cwd}")
            self._refresh()

    def _up(self):
        if self._cwd.parent != self._cwd:
            self._nav_to(self._cwd.parent)

    def _home(self):
        self._nav_to(DEMO_DIR)

    # ── Refresh browser ─────────────────────────────────────────────────────
    def _refresh(self):
        self.path_lbl.setText(str(self._cwd))
        try:
            self._entries = sorted(self._cwd.iterdir(),
                                   key=lambda p: (not p.is_dir(), p.name.lower()))
        except Exception:
            self._entries = []

        self.table.setRowCount(len(self._entries))
        dirs = files = 0
        C = Qt.AlignmentFlag.AlignCenter
        R = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter

        for i, p in enumerate(self._entries):
            try: st = p.lstat()
            except Exception: st = None

            is_dir  = p.is_dir()
            is_link = p.is_symlink()
            is_exec = st and not is_dir and bool(st.st_mode & 0o111)

            icon  = "📁" if is_dir else ("🔗" if is_link else "📄")
            color = ACCENT if is_dir else (PURPLE if is_link else (GREEN if is_exec else TEXT))
            size_s = "—" if is_dir else (fmt_size(st.st_size) if st else "?")
            date_s = (datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
                      if st else "?")
            perm_s = fmt_perm(st.st_mode) if st else "?"

            if is_dir: dirs += 1
            else: files += 1

            self.table.setItem(i, 0, cell(icon,   color, C))
            self.table.setItem(i, 1, cell(p.name, color))
            self.table.setItem(i, 2, cell(size_s, MUTED, R))
            self.table.setItem(i, 3, cell(date_s, MUTED))
            self.table.setItem(i, 4, cell(perm_s, MUTED))

        self.file_status.setText(f"{dirs} thư mục, {files} file  —  {self._cwd}")

    def _selected(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self._entries): return None
        return self._entries[row]

    def _on_dbl(self, row, _):
        if row >= len(self._entries): return
        p = self._entries[row]
        if p.is_dir():
            self._nav_to(p)
        else:
            self._edit_file()

    # ── C process ────────────────────────────────────────────────────────────
    def _start(self):
        exe = C_DIR / "file_io"
        if not exe.exists():
            self.term.append("[!] Chưa build. Chạy lệnh:\n  make -C ~/Documents/Baitaplon/Bai1/2_process_file_socket"); return
        if self._worker and self._worker.isRunning(): return
        DEMO_DIR.mkdir(exist_ok=True)
        self.start_b.setEnabled(False); self.stop_b.setEnabled(True)
        self.st_lbl.setText("● running")
        self.st_lbl.setStyleSheet(f"color:{GREEN};background:transparent;font-size:9pt;")
        self.term.append(f"$ cd {DEMO_DIR} && ./file_io")
        self._in_content = False; self._read_buf = []
        self._worker = InteractiveWorker(["stdbuf", "-oL", str(exe)], cwd=str(DEMO_DIR))
        self._worker.line.connect(self._on_c_line)
        self._worker.done.connect(self._done)
        self._worker.start()

    def _stop_proc(self):
        if self._worker: self._worker.stop()

    def _done(self, code):
        self._worker = None
        self.start_b.setEnabled(True); self.stop_b.setEnabled(False)
        self.st_lbl.setText("○ xong")
        self.st_lbl.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        self.term.append(f"\n[exit {code}]")
        self._refresh()

    def _on_c_line(self, ln):
        """Xử lý output từ file_io.c — phát hiện vùng nội dung file."""
        if "--- NOI DUNG ---" in ln:
            self._in_content = True
            self._read_buf = []
        elif self._in_content and "----------------" in ln:
            self._in_content = False
            self.editor.setPlainText("\n".join(self._read_buf))
            self.edit_lbl.setText(f"📝 {self._editing.name}" if self._editing else "📝")
        elif self._in_content:
            self._read_buf.append(ln)
        self.term.append(ln)

    def _send(self, cmd):
        if not self._worker or not self._worker.isRunning():
            self.term.append("[!] Nhấn ▶ Start trước."); return
        self._worker.send(cmd)
        QTimer.singleShot(400, self._refresh)

    # ── Thao tác CRUD ────────────────────────────────────────────────────────
    def _create_file(self):
        name, ok = QInputDialog.getText(self, "Create File", "Tên file:")
        if ok and name.strip(): self._send(f"create {name.strip()}")

    def _mkdir(self):
        name, ok = QInputDialog.getText(self, "Create Dir", "Tên thư mục:")
        if ok and name.strip(): self._send(f"mkdir {name.strip()}")

    def _edit_file(self):
        p = self._selected()
        if not p: self.file_status.setText("Chọn 1 file để Edit"); return
        if p.is_dir(): self.file_status.setText("Không thể sửa thư mục"); return
        self._editing = p
        self.edit_lbl.setText(f"📝 {p.name}  (đang đọc qua C...)")
        self.editor.clear()
        # Gửi lệnh read vào file_io.c — output sẽ được parse bởi _on_c_line()
        self._send(f"read {p.name}")

    def _save(self):
        if not self._editing:
            self.file_status.setText("Chưa chọn file để Save"); return
        exe = C_DIR / "file_writer"
        if not exe.exists():
            self.term.append("[!] file_writer chưa build. Chạy: make"); return
        content = self.editor.toPlainText()
        path = str(self._editing)
        self.term.append(f'\n<span style="color:#f97316;">$ ./file_writer {self._editing.name}</span>')

        class _WriteWorker(QThread):
            line = Signal(str)
            done = Signal(int)
            def __init__(self, exe, path, content):
                super().__init__(); self.exe = exe; self.path = path; self.content = content
            def run(self):
                try:
                    p = subprocess.Popen([str(self.exe), self.path],
                                         stdin=subprocess.PIPE,
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         text=True)
                    stdout, _ = p.communicate(input=self.content)
                    for ln in stdout.splitlines(): self.line.emit(ln)
                    self.done.emit(p.returncode)
                except Exception as e:
                    self.line.emit(f"[!] {e}"); self.done.emit(1)

        self._write_worker = _WriteWorker(exe, path, content)
        self._write_worker.line.connect(self.term.append)
        self._write_worker.done.connect(lambda code: (
            self.file_status.setText(f"Đã lưu: {self._editing.name}" if code == 0 else "[FAIL] Lưu thất bại"),
            self._refresh()
        ))
        self._write_worker.start()

    def _close_editor(self):
        self._editing = None
        self.editor.clear()
        self.edit_lbl.setText("📝 Chọn file → nhấn Edit")

    def _stat(self):
        p = self._selected()
        name = p.name if p else ""
        name, ok = QInputDialog.getText(self, "Stat", "Tên file/thư mục:", text=name)
        if ok and name.strip(): self._send(f"stat {name.strip()}")

    def _rename(self):
        p = self._selected()
        old, ok = QInputDialog.getText(self, "Rename", "Tên cũ:", text=p.name if p else "")
        if not ok or not old.strip(): return
        new, ok2 = QInputDialog.getText(self, "Rename", "Tên mới:")
        if ok2 and new.strip(): self._send(f"rename {old.strip()} {new.strip()}")

    def _delete(self):
        p = self._selected()
        name, ok = QInputDialog.getText(self, "Delete", "Tên file/thư mục:", text=p.name if p else "")
        if not ok or not name.strip(): return
        reply = QMessageBox.question(self, "Xác nhận", f"Xóa '{name.strip()}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self._send(f"delete {name.strip()}")

    def _list(self):
        self._send("list .")
