"""
FileView — Shell Script: Quản lý File
Ý 1: Gọi file_manager.sh với tham số đầu vào, log shell command ra terminal

Layout:
  Trên: nav bar + file browser (navigatable)
  Giữa: nút thao tác
  Dưới: shell log | text editor (splitter ngang)
"""
import datetime
import subprocess
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QFrame,
    QLabel, QTextEdit, QInputDialog, QMessageBox, QScrollArea,
)
from PyQt6.QtCore import Qt, QTimer, QThread
from PyQt6.QtCore import pyqtSignal as Signal
from PyQt6.QtGui import QFont

from common import (SHELL_DIR, ACCENT, MUTED, TEXT, GREEN, PURPLE, RED,
                    make_table, cell, btn, section_label, fmt_size, fmt_perm)

SCRIPT   = SHELL_DIR / "file_manager.sh"
DEMO_DIR = Path("/tmp/file_shell")
TERM     = "background:#010409;color:#93c5fd;font-family:Consolas,monospace;font-size:10pt;border:none;border-radius:6px;padding:6px;"


class _Worker(QThread):
    line = Signal(str)
    done = Signal(int)
    def __init__(self, args, cwd):
        super().__init__(); self.args = args; self.cwd = str(cwd)
    def run(self):
        try:
            p = subprocess.Popen(["bash", str(SCRIPT)] + self.args,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, cwd=self.cwd)
            for ln in p.stdout: self.line.emit(ln.rstrip())
            self.done.emit(p.wait())
        except Exception as e:
            self.line.emit(str(e)); self.done.emit(1)


class FileView(QWidget):
    def __init__(self):
        super().__init__()
        DEMO_DIR.mkdir(exist_ok=True)
        self._cwd     = DEMO_DIR
        self._history = []
        self._entries = []
        self._editing = None
        self._worker  = None
        self._build()
        self._load()

    def _build(self):
        root = QVBoxLayout(self); root.setSpacing(0); root.setContentsMargins(0, 0, 0, 0)

        # Scroll area bao toàn bộ nội dung
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        inner = QWidget(); lo = QVBoxLayout(inner)
        lo.setSpacing(6); lo.setContentsMargins(8, 8, 8, 8)
        scroll.setWidget(inner)
        root.addWidget(scroll)

        sp = QSplitter(Qt.Orientation.Vertical)

        # ── Phần trên: nav + browser ─────────────────────────────────────
        top = QWidget(); tlo = QVBoxLayout(top)
        tlo.setContentsMargins(0, 0, 0, 0); tlo.setSpacing(4)

        nav = QFrame(); nav.setObjectName("toolbar")
        navl = QHBoxLayout(nav); navl.setContentsMargins(10, 6, 10, 6)
        for label, fn in [("← Back", self._back), ("↑ Up", self._up), ("⌂ /tmp/file_shell", self._home)]:
            navl.addWidget(self._nav_btn(label, fn))
        navl.addStretch()
        self.path_lbl = QLabel()
        self.path_lbl.setStyleSheet(f"color:{ACCENT};background:transparent;font-weight:bold;")
        ref_b = btn("⟳", None, 40); ref_b.clicked.connect(self._load)
        navl.addWidget(self.path_lbl); navl.addWidget(ref_b)
        tlo.addWidget(nav)

        self.table = make_table(
            ["", "Tên", "Kích thước", "Ngày sửa", "Quyền"],
            [26, 0, 100, 160, 120], stretch_col=1)
        self.table.cellDoubleClicked.connect(self._dbl)
        tlo.addWidget(self.table)

        self.file_status = QLabel()
        self.file_status.setStyleSheet(f"color:{MUTED};font-size:9pt;background:transparent;")
        tlo.addWidget(self.file_status)
        sp.addWidget(top)

        # ── Phần giữa: nút thao tác ──────────────────────────────────────
        act_w = QWidget(); alo = QVBoxLayout(act_w)
        alo.setContentsMargins(0, 0, 0, 4); alo.setSpacing(4)
        alo.addWidget(section_label("  THAO TÁC  (shell commands — file_manager.sh)"))

        for row_defs in [
            [("📄 New File",    None,      self._new_file),
             ("📁 New Folder",  None,      self._new_folder),
             ("✏  Rename",      None,      self._rename),
             ("📋 Copy",        None,      self._copy),
             ("✂  Move",        None,      self._move)],
            [("🗑  Delete",      "#3d0000", self._delete),
             ("📝 Edit",        "#001529", self._edit_file),
             ("📊 Info",        None,      self._info),
             ("🔍 Find",        None,      self._find),
             ("🔒 Chmod",       None,      self._chmod)],
        ]:
            rh = QHBoxLayout(); rh.setSpacing(4)
            for label, color, fn in row_defs:
                b = btn(label, color); b.clicked.connect(fn); rh.addWidget(b)
            rh.addStretch(); alo.addLayout(rh)

        sp.addWidget(act_w)

        # ── Phần dưới: shell log | text editor ───────────────────────────
        bot_sp = QSplitter(Qt.Orientation.Horizontal)

        # Shell log
        log_w = QWidget(); ll = QVBoxLayout(log_w)
        ll.setContentsMargins(0, 0, 0, 0); ll.setSpacing(2)
        lh = QHBoxLayout()
        lh.addWidget(section_label("  SHELL LOG  —  lệnh đang thực thi"))
        self.sh_st = QLabel(); self.sh_st.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        clr_b = btn("Clear", None, 60); clr_b.clicked.connect(lambda: self.log.clear())
        lh.addWidget(self.sh_st); lh.addStretch(); lh.addWidget(clr_b)
        ll.addLayout(lh)
        self.log = QTextEdit(); self.log.setReadOnly(True)
        self.log.setStyleSheet(TERM); self.log.setFont(QFont("Consolas", 10))
        ll.addWidget(self.log)
        bot_sp.addWidget(log_w)

        # Text editor
        edit_w = QWidget(); elo = QVBoxLayout(edit_w)
        elo.setContentsMargins(0, 0, 0, 0); elo.setSpacing(2)
        eh = QHBoxLayout()
        self.edit_lbl = QLabel("📝 Double-click file để mở")
        self.edit_lbl.setStyleSheet(f"color:{ACCENT};background:transparent;font-weight:bold;font-size:9pt;")
        self.save_b  = btn("💾 Save", "#003d00", 90); self.save_b.clicked.connect(self._save)
        self.close_b = btn("✕",       "#3d0000",  36); self.close_b.clicked.connect(self._close_editor)
        eh.addWidget(self.edit_lbl); eh.addStretch(); eh.addWidget(self.save_b); eh.addWidget(self.close_b)
        elo.addLayout(eh)
        self.editor = QTextEdit()
        self.editor.setFont(QFont("Consolas", 10))
        self.editor.setPlaceholderText("Double-click vào file để mở và chỉnh sửa...")
        elo.addWidget(self.editor)
        bot_sp.addWidget(edit_w)
        bot_sp.setSizes([500, 380])
        sp.addWidget(bot_sp)

        sp.setSizes([320, 110, 260])
        lo.addWidget(sp)

    def _nav_btn(self, label, fn):
        b = btn(label); b.clicked.connect(fn); return b

    # ── File browser ─────────────────────────────────────────────────────
    def _load(self):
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
        return self._entries[row] if 0 <= row < len(self._entries) else None

    def _dbl(self, row, _):
        if row >= len(self._entries): return
        p = self._entries[row]
        if p.is_dir():
            self._history.append(self._cwd); self._cwd = p; self._load()
        else:
            self._open_editor(p)

    def _back(self):
        if self._history: self._cwd = self._history.pop(); self._load()

    def _up(self):
        if self._cwd.parent != self._cwd:
            self._history.append(self._cwd); self._cwd = self._cwd.parent; self._load()

    def _home(self):
        self._history.append(self._cwd); self._cwd = DEMO_DIR; self._load()

    # ── Chạy script ──────────────────────────────────────────────────────
    def _sh(self, args, refresh=True):
        if self._worker and self._worker.isRunning():
            self.log.append("[!] Đang chạy, chờ..."); return
        self.log.append(f'\n<span style="color:#f97316;">$ bash file_manager.sh {" ".join(args)}</span>')
        self.sh_st.setText("● running"); self.sh_st.setStyleSheet(f"color:{GREEN};background:transparent;font-size:9pt;")
        self._worker = _Worker(list(args), self._cwd)
        self._worker.line.connect(self.log.append)
        self._worker.done.connect(lambda c: self._sh_done(c, refresh))
        self._worker.start()

    def _sh_done(self, code, refresh):
        self.sh_st.setText(f"○ exit {code}")
        self.sh_st.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        if refresh: QTimer.singleShot(300, self._load)

    # ── CRUD ─────────────────────────────────────────────────────────────
    def _setup(self):
        self._sh(["setup"])
        QTimer.singleShot(600, self._load)

    def _new_file(self):
        name, ok = QInputDialog.getText(self, "New File", "Tên file:")
        if ok and name.strip(): self._sh(["create", name.strip()])

    def _new_folder(self):
        name, ok = QInputDialog.getText(self, "New Folder", "Tên thư mục:")
        if ok and name.strip(): self._sh(["mkdir", name.strip()])

    def _rename(self):
        p = self._selected()
        if not p: return
        new, ok = QInputDialog.getText(self, "Rename", "Tên mới:", text=p.name)
        if ok and new.strip(): self._sh(["rename", p.name, new.strip()])

    def _copy(self):
        p = self._selected()
        if not p: return
        dest, ok = QInputDialog.getText(self, "Copy", "Đích:", text=str(self._cwd))
        if ok and dest.strip(): self._sh(["copy", str(p), dest.strip()])

    def _move(self):
        p = self._selected()
        if not p: return
        dest, ok = QInputDialog.getText(self, "Move", "Đích:", text=str(self._cwd))
        if ok and dest.strip(): self._sh(["move", str(p), dest.strip()])

    def _delete(self):
        p = self._selected()
        if not p: return
        reply = QMessageBox.question(self, "Xóa", f"Xóa '{p.name}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes: self._sh(["delete", p.name])

    def _info(self):
        p = self._selected()
        if not p: return
        self._sh(["info", p.name], refresh=False)

    def _find(self):
        pat, ok = QInputDialog.getText(self, "Find", "Pattern (vd: *.txt):")
        if ok and pat.strip(): self._sh(["find", pat.strip()], refresh=False)

    def _chmod(self):
        p = self._selected()
        if not p: return
        mode, ok = QInputDialog.getText(self, "Chmod", "Mode (vd: 755 hoặc 644):", text="644")
        if ok and mode.strip(): self._sh(["chmod", mode.strip(), p.name])

    # ── Text editor ──────────────────────────────────────────────────────
    def _open_editor(self, p):
        try: content = p.read_text(errors="replace")
        except Exception as e: QMessageBox.warning(self, "Lỗi", str(e)); return
        self._editing = p
        self.edit_lbl.setText(f"📝 {p.name}")
        self.editor.setPlainText(content)
        self._sh(["read", p.name], refresh=False)

    def _edit_file(self):
        p = self._selected()
        if p and not p.is_dir(): self._open_editor(p)

    def _save(self):
        if not self._editing: return
        content = self.editor.toPlainText()
        self._editing.write_text(content)
        self._sh(["write", self._editing.name, content], refresh=False)
        self.file_status.setText(f"Đã lưu: {self._editing.name}")

    def _close_editor(self):
        self._editing = None; self.editor.clear()
        self.edit_lbl.setText("📝 Double-click file để mở")
