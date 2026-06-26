"""Shared constants, helpers, and worker threads."""
import os, stat, subprocess
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton, QLineEdit, QTextEdit,
    QFrame, QTableWidget, QTableWidgetItem,
    QAbstractItemView, QHeaderView,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QFont

# ── Paths ─────────────────────────────────────────────────────────────────────
PROC_DIR  = Path("/proc/sysmod")
C_DIR     = Path(__file__).parent.parent / "2_process_file_socket"
SHELL_DIR = Path(__file__).parent.parent / "1_shell"

# ── Palette ───────────────────────────────────────────────────────────────────
ACCENT  = "#4a9eff"
BG      = "#0d1117"
CARD    = "#161b22"
SURFACE = "#21262d"
TEXT    = "#e6edf3"
MUTED   = "#8b949e"
GREEN   = "#3fb950"
RED     = "#f85149"
ORANGE  = "#d29922"
PURPLE  = "#bc8cff"

STATE_COLOR = {"R": GREEN, "S": PURPLE, "D": ORANGE, "T": ORANGE, "Z": RED}

# ── Stylesheets ───────────────────────────────────────────────────────────────
GLOBAL_STYLE = f"""
QWidget             {{ background:{BG}; color:{TEXT}; font-family:Consolas,monospace; font-size:10pt; }}
QFrame              {{ background:{CARD}; border-radius:8px; }}
QFrame#toolbar      {{ background:{SURFACE}; border-radius:6px; }}
QSplitter::handle   {{ background:{SURFACE}; }}
QLineEdit           {{ background:{SURFACE}; color:{TEXT}; border:1px solid #30363d;
                       border-radius:5px; padding:4px 8px; }}
QLineEdit:focus     {{ border:1px solid {ACCENT}; }}
QTextEdit           {{ background:#010409; color:#93c5fd; border:1px solid #30363d;
                       border-radius:6px; padding:4px; }}
QComboBox           {{ background:{SURFACE}; color:{TEXT}; border:1px solid #30363d;
                       border-radius:5px; padding:4px 8px; }}
QComboBox::drop-down {{ border:none; width:18px; }}
QComboBox QAbstractItemView {{ background:{CARD}; color:{TEXT}; border:1px solid #30363d; }}
QScrollBar:vertical {{ background:{BG}; width:7px; border-radius:3px; }}
QScrollBar::handle:vertical {{ background:#30363d; border-radius:3px; min-height:20px; }}
QScrollBar::handle:vertical:hover {{ background:{ACCENT}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0; }}
QScrollBar:horizontal {{ background:{BG}; height:7px; border-radius:3px; }}
QScrollBar::handle:horizontal {{ background:#30363d; border-radius:3px; }}
QScrollBar::handle:horizontal:hover {{ background:{ACCENT}; }}
QTableWidget        {{ background:{CARD}; color:{TEXT}; gridline-color:#21262d;
                       border:none; alternate-background-color:{SURFACE}; }}
QTableWidget::item:selected {{ background:#1f6feb; color:white; }}
QHeaderView::section {{ background:{BG}; color:{ACCENT}; font-weight:bold; border:none;
                         padding:5px; border-bottom:1px solid #30363d; }}
"""

BTN_STYLE = f"""
QPushButton         {{ background:{SURFACE}; color:{TEXT}; border:1px solid #30363d;
                       border-radius:6px; padding:5px 14px; font-weight:bold; }}
QPushButton:hover   {{ background:#292e36; border:1px solid {ACCENT}; }}
QPushButton:pressed {{ background:#1f6feb; border:1px solid {ACCENT}; }}
QPushButton:disabled {{ color:#484f58; border-color:#21262d; }}
"""

# ── Utility functions ─────────────────────────────────────────────────────────
def run(cmd, inp=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10, input=inp)
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return str(e)

def fmt_size(n):
    for u in ("B","KB","MB","GB"):
        if n < 1024: return f"{n:.0f} {u}"
        n /= 1024
    return f"{n:.1f} TB"

def fmt_perm(m):
    kinds = [(stat.S_ISDIR(m),"d"),(stat.S_ISLNK(m),"l")]
    s = next((k for ok,k in kinds if ok), "-")
    bits = [
        (stat.S_IRUSR,"r"),(stat.S_IWUSR,"w"),(stat.S_IXUSR,"x"),
        (stat.S_IRGRP,"r"),(stat.S_IWGRP,"w"),(stat.S_IXGRP,"x"),
        (stat.S_IROTH,"r"),(stat.S_IWOTH,"w"),(stat.S_IXOTH,"x"),
    ]
    return s + "".join(c if m & b else "-" for b,c in bits)

# ── Widget factories ──────────────────────────────────────────────────────────
def make_table(cols, widths=None, stretch_col=-1):
    t = QTableWidget(0, len(cols))
    t.setHorizontalHeaderLabels(cols)
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(26)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setAlternatingRowColors(True)
    t.horizontalHeader().setHighlightSections(False)
    hdr = t.horizontalHeader()
    if widths:
        for i,w in enumerate(widths):
            if w == 0:
                hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
            else:
                t.setColumnWidth(i, w)
                hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.Fixed)
    if stretch_col >= 0:
        hdr.setSectionResizeMode(stretch_col, QHeaderView.ResizeMode.Stretch)
    return t

def cell(text, color=None, align=None):
    item = QTableWidgetItem(str(text))
    if color: item.setForeground(QColor(color))
    if align: item.setTextAlignment(align)
    return item

def btn(label, bg=None, w=None):
    b = QPushButton(label)
    extra = f"QPushButton{{background:{bg};}}" if bg else ""
    b.setStyleSheet(BTN_STYLE + extra)
    if w: b.setFixedWidth(w)
    return b

def section_label(text):
    l = QLabel(text)
    l.setStyleSheet(f"color:{ACCENT}; font-size:9pt; font-weight:bold; background:transparent;")
    return l

# ── Background workers ────────────────────────────────────────────────────────
class Worker(QThread):
    """Chạy command trong nền, emit từng dòng output."""
    line = pyqtSignal(str)
    done = pyqtSignal(int)

    def __init__(self, cmd):
        super().__init__(); self.cmd = cmd

    def run(self):
        try:
            p = subprocess.Popen(self.cmd, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True)
            for ln in p.stdout: self.line.emit(ln.rstrip())
            self.done.emit(p.wait())
        except Exception as e:
            self.line.emit(str(e)); self.done.emit(1)


class InteractiveWorker(QThread):
    """Chạy command có stdin — dùng để gửi input vào client/server."""
    line = pyqtSignal(str)
    done = pyqtSignal(int)

    def __init__(self, cmd, cwd=None):
        super().__init__(); self.cmd = cmd; self.cwd = cwd; self._proc = None

    def run(self):
        try:
            self._proc = subprocess.Popen(
                self.cmd, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1, cwd=self.cwd,
            )
            for ln in self._proc.stdout: self.line.emit(ln.rstrip())
            self.done.emit(self._proc.wait())
        except Exception as e:
            self.line.emit(str(e)); self.done.emit(1)

    def send(self, text):
        """Gửi text vào stdin của process."""
        if self._proc and self._proc.stdin and not self._proc.stdin.closed:
            try:
                self._proc.stdin.write(text + "\n")
                self._proc.stdin.flush()
            except Exception: pass

    def stop(self):
        if self._proc:
            try: self._proc.terminate()
            except Exception: pass


class ScriptWorker(QThread):
    """Chạy bash script với danh sách input (choices) pipe vào stdin.
    Mỗi action: gửi choice + extra inputs + '0' (exit) rồi đọc output.
    """
    line = pyqtSignal(str)
    done = pyqtSignal(int)

    def __init__(self, script_path, inputs: list):
        super().__init__()
        self.script  = str(script_path)
        self.inputs  = inputs   # list of str, ví dụ ["1"] hay ["4", "vim"]

    def run(self):
        stdin_str = "\n".join(self.inputs + ["0"]) + "\n"
        try:
            proc = subprocess.Popen(
                ["bash", self.script],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True,
            )
            proc.stdin.write(stdin_str)
            proc.stdin.close()
            for ln in proc.stdout:
                self.line.emit(ln.rstrip())
            self.done.emit(proc.wait())
        except Exception as e:
            self.line.emit(str(e)); self.done.emit(1)
