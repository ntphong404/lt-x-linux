"""
CSocketView — Lập trình C: Socket và Network
Ý 2: TCP socket (multi-client broadcast) + thông tin mạng

Layout:
  Trái:  TCP Server — card + terminal
  Phải:  TCP Client — card + terminal
  Dưới:  Network interfaces + connections (psutil)
"""
import psutil
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QLabel, QLineEdit, QTextEdit, QFrame,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from common import (C_DIR, ACCENT, GREEN, RED, MUTED, TEXT,
                    make_table, cell, btn, section_label, InteractiveWorker)

TERM = "background:#010409;color:#93c5fd;font-family:Consolas,monospace;font-size:10pt;border:none;border-radius:6px;padding:6px;"


def _addr(a):
    return f"{a.ip}:{a.port}" if hasattr(a, "ip") else str(a)


class CSocketView(QWidget):
    def __init__(self):
        super().__init__()
        self._workers = {"server": None, "client": None, "client2": None}
        self._build()
        self._load_net()

    def _build(self):
        lo = QVBoxLayout(self); lo.setSpacing(6); lo.setContentsMargins(8, 8, 8, 8)

        sp = QSplitter(Qt.Orientation.Vertical)

        # ── Top: Server + Client side by side ─────────────────────────────
        top = QWidget(); tlo = QHBoxLayout(top)
        tlo.setContentsMargins(0, 0, 0, 0); tlo.setSpacing(6)

        for key, title, desc in [
            ("server", "TCP Chat Server  :8888",
             "socket() → bind() → listen() → accept()\n"
             "pthread_create() — mỗi client 1 thread riêng\n"
             "broadcast() — gửi message tới TẤT CẢ client khác\n\n"
             "⚠ Chạy Server TRƯỚC, sau đó chạy 2 Client"),
            ("client", "TCP Chat Client 1 → :8888",
             "socket() → connect(127.0.0.1:8888)\n"
             "send()        — gửi tin nhắn lên server\n"
             "recv_thread   — nhận broadcast từ client khác\n\n"
             "→ Gõ tin nhắn → Client 2 nhận được"),
            ("client2", "TCP Chat Client 2 → :8888",
             "Cùng code với Client 1 — instance thứ 2\n"
             "socket() → connect(127.0.0.1:8888)\n"
             "send()        — gửi tin nhắn\n"
             "recv_thread   — nhận từ Client 1\n\n"
             "→ Gõ tin nhắn → Client 1 nhận được"),
        ]:
            panel = self._make_panel(key, title, desc)
            tlo.addWidget(panel)

        sp.addWidget(top)

        # ── Bottom: Network info ───────────────────────────────────────────
        bot = QWidget(); blo = QVBoxLayout(bot)
        blo.setContentsMargins(0, 0, 0, 0); blo.setSpacing(4)

        blo.addWidget(section_label("  NETWORK INFO  (psutil)"))
        ref_b = btn("⟳ Refresh", None, 100); ref_b.clicked.connect(self._load_net)

        rh = QHBoxLayout(); rh.addStretch(); rh.addWidget(ref_b)
        blo.addLayout(rh)

        net_sp = QSplitter(Qt.Orientation.Horizontal)

        iface_w = QWidget(); il = QVBoxLayout(iface_w); il.setContentsMargins(0,0,0,0)
        il.addWidget(QLabel("  Interfaces"))
        self.iface_table = make_table(
            ["Interface","IP","MAC","Speed","Up"],
            [100, 130, 140, 70, 50], stretch_col=1)
        il.addWidget(self.iface_table)
        net_sp.addWidget(iface_w)

        conn_w = QWidget(); cl = QVBoxLayout(conn_w); cl.setContentsMargins(0,0,0,0)
        cl.addWidget(QLabel("  Connections (TCP/UDP)"))
        self.conn_table = make_table(
            ["Proto","Local","Remote","Status"],
            [60, 160, 160, 100], stretch_col=1)
        cl.addWidget(self.conn_table)
        net_sp.addWidget(conn_w)

        blo.addWidget(net_sp)
        sp.addWidget(bot)

        sp.setSizes([440, 280])
        lo.addWidget(sp)

    def _make_panel(self, key, title, desc_text):
        frame = QFrame()
        fl = QVBoxLayout(frame); fl.setContentsMargins(6, 6, 6, 6); fl.setSpacing(4)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(f"color:{ACCENT};font-weight:bold;background:transparent;font-size:10pt;")
        fl.addWidget(title_lbl)

        desc = QLabel(desc_text)
        desc.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        desc.setWordWrap(True)
        fl.addWidget(desc)

        ctl = QHBoxLayout(); ctl.setSpacing(4)
        run_b  = btn("▶ Run",  "#003d00", 76); run_b.clicked.connect(lambda _, k=key: self._run(k))
        stop_b = btn("■ Stop", "#3d0000", 76); stop_b.setEnabled(False)
        stop_b.clicked.connect(lambda _, k=key: self._stop(k))
        clr_b  = btn("Clear",  None,       64); clr_b.clicked.connect(lambda _, k=key: self._ui(k)["term"].clear())
        st_lbl = QLabel("○"); st_lbl.setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        for w in (run_b, stop_b, clr_b): ctl.addWidget(w)
        ctl.addWidget(st_lbl); ctl.addStretch()
        fl.addLayout(ctl)

        term = QTextEdit(); term.setReadOnly(True)
        term.setStyleSheet(TERM); term.setFont(QFont("Consolas", 10))
        fl.addWidget(term)

        # Input row (chỉ hiện khi đang chạy)
        inp_row = QWidget(); ir = QHBoxLayout(inp_row); ir.setContentsMargins(0,0,0,0)
        inp_e = QLineEdit()
        inp_e.setPlaceholderText("Gõ tin nhắn → Enter  |  'quit' để thoát")
        send_b = btn("Send ↵", "#003d00", 90)
        send_b.clicked.connect(lambda _, k=key: self._send(k))
        inp_e.returnPressed.connect(lambda k=key: self._send(k))
        ir.addWidget(inp_e); ir.addWidget(send_b)
        inp_row.setVisible(False)
        fl.addWidget(inp_row)

        # Store UI refs
        if not hasattr(self, "_panels"): self._panels = {}
        self._panels[key] = {
            "run": run_b, "stop": stop_b, "st": st_lbl,
            "term": term, "inp": inp_e, "inp_row": inp_row,
        }
        return frame

    def _ui(self, key): return self._panels[key]

    def _run(self, key):
        # client và client2 đều dùng cùng 1 binary "client"
        bin_name = "client" if key.startswith("client") else key
        exe = C_DIR / bin_name
        if not exe.exists():
            self._ui(key)["term"].append("[!] Chưa build. Vào tab Tiến trình → 🔨 Build."); return
        if self._workers[key] and self._workers[key].isRunning():
            self._ui(key)["term"].append("[!] Đang chạy rồi."); return

        ui = self._ui(key)
        ui["run"].setEnabled(False); ui["stop"].setEnabled(True)
        ui["inp_row"].setVisible(True)
        ui["st"].setText("● running"); ui["st"].setStyleSheet(f"color:{GREEN};background:transparent;font-size:9pt;")
        ui["term"].append(f"\n$ ./{bin_name}")

        w = InteractiveWorker(["stdbuf", "-oL", str(exe)])
        w.line.connect(lambda ln, k=key: self._ui(k)["term"].append(ln))
        w.done.connect(lambda c, k=key: self._done(c, k))
        self._workers[key] = w; w.start()

    def _stop(self, key):
        w = self._workers.get(key)
        if w: w.stop()

    def _send(self, key):
        ui = self._ui(key)
        text = ui["inp"].text().strip()
        if not text: return
        w = self._workers.get(key)
        if w and w.isRunning():
            ui["term"].append(f'<span style="color:{GREEN};">&gt; {text}</span>')
            w.send(text)
        else:
            ui["term"].append("[!] Process chưa chạy.")
        ui["inp"].clear()

    def _done(self, code, key):
        self._workers[key] = None
        ui = self._ui(key)
        ui["run"].setEnabled(True); ui["stop"].setEnabled(False)
        ui["inp_row"].setVisible(False)
        ui["st"].setText("○ xong"); ui["st"].setStyleSheet(f"color:{MUTED};background:transparent;font-size:9pt;")
        if code >= 0:
            ui["term"].append(f"\n[exit {code}]")

    def _load_net(self):
        # Interfaces
        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        rows  = []
        for name, slist in addrs.items():
            ip  = next((s.address for s in slist if s.family == 2), "—")
            mac = next((s.address for s in slist if s.family not in (2, 10)), "—")
            st  = stats.get(name)
            spd = f"{st.speed}M" if st and st.speed else "—"
            up  = "↑" if st and st.isup else "↓"
            rows.append((name, ip, mac, spd, up))
        self.iface_table.setRowCount(len(rows))
        C = Qt.AlignmentFlag.AlignCenter
        for i, (n, ip, mac, spd, up) in enumerate(rows):
            col = GREEN if up == "↑" else MUTED
            self.iface_table.setItem(i, 0, cell(n,   ACCENT))
            self.iface_table.setItem(i, 1, cell(ip,  TEXT))
            self.iface_table.setItem(i, 2, cell(mac, MUTED))
            self.iface_table.setItem(i, 3, cell(spd, MUTED, C))
            self.iface_table.setItem(i, 4, cell(up,  col,   C))

        # Connections
        try: conns = psutil.net_connections(kind="inet")
        except Exception: conns = []
        self.conn_table.setRowCount(len(conns))
        for i, c in enumerate(conns):
            proto  = "TCP" if c.type == 1 else "UDP"
            local  = _addr(c.laddr) if c.laddr else "—"
            remote = _addr(c.raddr) if c.raddr else "—"
            status = c.status or "—"
            self.conn_table.setItem(i, 0, cell(proto,  MUTED))
            self.conn_table.setItem(i, 1, cell(local,  TEXT))
            self.conn_table.setItem(i, 2, cell(remote, MUTED))
            self.conn_table.setItem(i, 3, cell(status, ACCENT if status=="ESTABLISHED" else MUTED))
