from __future__ import annotations

import html
import logging
from datetime import datetime

import psutil
from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, QTimer, Signal, Slot
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from jarvis_assistant.config import Settings
from jarvis_assistant.engine import AssistantEngine
from jarvis_assistant.ui.hud_widgets import (
    HolographicCanvas,
    TelemetryBar,
    VoiceWaveformWidget,
)
from jarvis_assistant.ui.orb import JarvisOrb
from jarvis_assistant.voice import VoiceService

logger = logging.getLogger(__name__)


class WorkerSignals(QObject):
    result = Signal(str)
    error = Signal(str)


class CommandWorker(QRunnable):
    def __init__(self, engine: AssistantEngine, text: str) -> None:
        super().__init__()
        self.engine = engine
        self.text = text
        self.signals = WorkerSignals()

    @Slot()
    def run(self) -> None:
        try:
            self.signals.result.emit(self.engine.process(self.text))
        except Exception as exc:
            logger.exception("Command worker failed for input: %s", self.text)
            self.signals.error.emit(str(exc))


class TelemetrySignals(QObject):
    updated = Signal(dict)


class TelemetryWorker(QRunnable):
    """Collects psutil system telemetry off the GUI thread."""

    def __init__(self) -> None:
        super().__init__()
        self.signals = TelemetrySignals()

    @Slot()
    def run(self) -> None:
        try:
            cpu = psutil.cpu_percent(interval=None)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            pids = psutil.pids()

            procs: list[tuple[float, str]] = []
            for proc in psutil.process_iter(["name", "memory_percent"]):
                try:
                    info = proc.info
                    name = info.get("name") or "unknown"
                    mp = float(info.get("memory_percent") or 0.0)
                    procs.append((mp, name))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            procs.sort(reverse=True)
            top_procs = [(name, mp) for mp, name in procs[:4]]

            if_stats = psutil.net_if_stats()
            active_ifaces = [
                name
                for name, st in if_stats.items()
                if st.isup and "loopback" not in name.lower()
            ]

            self.signals.updated.emit(
                {
                    "cpu": cpu,
                    "ram_pct": mem.percent,
                    "ram_used_gb": mem.used / (1024**3),
                    "ram_total_gb": mem.total / (1024**3),
                    "disk_pct": disk.percent,
                    "proc_count": len(pids),
                    "top_procs": top_procs,
                    "net_online": bool(active_ifaces),
                    "net_ifaces": active_ifaces[:2],
                }
            )
        except Exception:
            logger.debug("Telemetry collection failed", exc_info=True)


class Bridge(QObject):
    async_message = Signal(str)
    voice_command = Signal(str)
    voice_status = Signal(str)


class MainWindow(QMainWindow):
    def __init__(
        self,
        settings: Settings,
        engine: AssistantEngine,
    ) -> None:
        super().__init__()
        self.settings = settings
        self.engine = engine
        self.pool = QThreadPool.globalInstance()
        self.bridge = Bridge()
        self._active_tasks = 0
        self._message_count = 0
        self._current_task_text = "Idle"
        self._is_closing = False
        self._telemetry_in_flight = False

        # Prime psutil non-blocking cpu_percent baseline
        psutil.cpu_percent(interval=None)

        self.bridge.async_message.connect(self._handle_async_message)
        self.bridge.voice_command.connect(self._handle_voice_command)
        self.bridge.voice_status.connect(self._set_status)

        self.engine.on_async_message = self.bridge.async_message.emit

        self.voice = VoiceService(
            settings,
            on_command=self.bridge.voice_command.emit,
            on_status=self.bridge.voice_status.emit,
        )

        self.setWindowTitle(f"{settings.assistant_name} // Neural Core Command Centre")
        self.resize(1360, 840)
        self.setMinimumSize(1080, 680)
        if settings.always_on_top:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)

        self._build_ui()
        self._apply_styles()
        self._set_orb_state("idle")
        self._update_clock()
        self._refresh_telemetry()

        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self._update_clock)
        self._clock_timer.start(1000)

        self._telemetry_timer = QTimer(self)
        self._telemetry_timer.timeout.connect(self._refresh_telemetry)
        self._telemetry_timer.start(2500)

        self._add_message(
            settings.assistant_name,
            "Neural Core online. All local skills and telemetry systems nominal.",
            assistant=True,
        )

        if settings.voice_enabled:
            self.voice_toggle.setChecked(True)
            self._toggle_voice(True)

    def _build_ui(self) -> None:
        root = HolographicCanvas()
        root.setObjectName("hudRoot")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(16, 14, 16, 14)
        root_layout.setSpacing(12)

        # --- TOP STATUS STRIP ---
        top_bar = QWidget()
        top_bar.setObjectName("topBar")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(16, 10, 16, 10)
        top_layout.setSpacing(14)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title = QLabel(self.settings.assistant_name)
        title.setObjectName("title")
        subtitle = QLabel("NEURAL CORE // PERSONAL AI COMMAND CENTRE")
        subtitle.setObjectName("subtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)

        self.clock_label = QLabel("--:--:--")
        self.clock_label.setObjectName("clockLabel")
        self.clock_label.setAlignment(Qt.AlignCenter)

        ai_text = (
            f"AI: OPENAI ({self.settings.openai_model})"
            if self.engine.ai_provider.is_configured
            else "AI: OFFLINE FALLBACK"
        )
        self.ai_badge = QLabel(ai_text)
        self.ai_badge.setObjectName(
            "badgeOk" if self.engine.ai_provider.is_configured else "badgeWarn"
        )

        self.net_badge = QLabel("NET: CHECKING")
        self.net_badge.setObjectName("badgeNeutral")

        self.state_badge = QLabel("STATE: IDLE")
        self.state_badge.setObjectName("stateBadge")

        top_layout.addLayout(title_col)
        top_layout.addStretch(1)
        top_layout.addWidget(self.clock_label)
        top_layout.addStretch(1)
        top_layout.addWidget(self.ai_badge)
        top_layout.addWidget(self.net_badge)
        top_layout.addWidget(self.state_badge)

        # --- 3-COLUMN BODY ---
        body_layout = QHBoxLayout()
        body_layout.setSpacing(14)

        # 1. LEFT PANEL: Identity, Memory, Quick Actions, Recent, Conversation
        left_panel = QWidget()
        left_panel.setObjectName("leftPanel")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(14, 14, 14, 14)
        left_layout.setSpacing(10)

        left_header = QLabel("CORE MEMORY & COMMAND LOG")
        left_header.setObjectName("sectionTitle")

        self.memory_label = QLabel("Session: 0 messages • 5 Local Skills")
        self.memory_label.setObjectName("metaLabel")

        quick_row = QHBoxLayout()
        quick_row.setSpacing(6)
        for label, cmd in (
            ("Time", "What time is it?"),
            ("System", "System status"),
            ("Calc", "Open calculator"),
            ("YouTube", "Open YouTube"),
            ("10s Timer", "Set a timer for 10 seconds"),
        ):
            btn = QPushButton(label)
            btn.setObjectName("quickBtn")
            btn.clicked.connect(lambda _checked=False, c=cmd: self._process_user_text(c))
            quick_row.addWidget(btn)

        recent_title = QLabel("RECENT COMMANDS")
        recent_title.setObjectName("subSectionTitle")
        self.recent_list = QListWidget()
        self.recent_list.setObjectName("recentList")
        self.recent_list.setMaximumHeight(88)
        self.recent_list.itemClicked.connect(self._on_recent_clicked)

        conv_title = QLabel("CONVERSATION STREAM")
        conv_title.setObjectName("subSectionTitle")

        self.messages_widget = QWidget()
        self.messages_layout = QVBoxLayout(self.messages_widget)
        self.messages_layout.setAlignment(Qt.AlignTop)
        self.messages_layout.setSpacing(8)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.messages_widget)
        scroll.setObjectName("chatScroll")
        self.scroll = scroll

        left_layout.addWidget(left_header)
        left_layout.addWidget(self.memory_label)
        left_layout.addLayout(quick_row)
        left_layout.addWidget(recent_title)
        left_layout.addWidget(self.recent_list)
        left_layout.addWidget(conv_title)
        left_layout.addWidget(scroll, 1)

        # 2. CENTER PANEL: Hero Custom S.U.Z.I. V4 Neural Core Orb + Waveform
        center_panel = QWidget()
        center_panel.setObjectName("centerPanel")
        center_layout = QVBoxLayout(center_panel)
        center_layout.setContentsMargins(12, 12, 12, 12)
        center_layout.setSpacing(10)

        self.orb = JarvisOrb()
        self.orb.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        orb_footer = QWidget()
        orb_footer.setObjectName("orbFooter")
        orb_footer_layout = QVBoxLayout(orb_footer)
        orb_footer_layout.setContentsMargins(14, 10, 14, 10)
        orb_footer_layout.setSpacing(6)

        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("status")
        self.status_label.setAlignment(Qt.AlignCenter)

        self.waveform = VoiceWaveformWidget()

        orb_footer_layout.addWidget(self.status_label)
        orb_footer_layout.addWidget(self.waveform)

        center_layout.addWidget(self.orb, 1)
        center_layout.addWidget(orb_footer)

        # 3. RIGHT PANEL: System Telemetry, Processes, AI & Voice Status
        right_panel = QWidget()
        right_panel.setObjectName("rightPanel")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(14, 14, 14, 14)
        right_layout.setSpacing(10)

        right_header = QLabel("SYSTEM TELEMETRY")
        right_header.setObjectName("sectionTitle")

        self.cpu_label = QLabel("CPU: --%")
        self.cpu_label.setObjectName("metricLabel")
        self.cpu_bar = TelemetryBar()

        self.ram_label = QLabel("RAM: --% (-- / -- GB)")
        self.ram_label.setObjectName("metricLabel")
        self.ram_bar = TelemetryBar()

        self.disk_label = QLabel("DISK: --%")
        self.disk_label.setObjectName("metricLabel")
        self.disk_bar = TelemetryBar()

        proc_title = QLabel("ACTIVE PROCESSES")
        proc_title.setObjectName("subSectionTitle")
        self.proc_label = QLabel("Sampling processes…")
        self.proc_label.setObjectName("monoBlock")
        self.proc_label.setWordWrap(True)

        ai_title = QLabel("AI & TASK ENGINE")
        ai_title.setObjectName("subSectionTitle")
        provider_desc = (
            f"Provider: OpenAI Responses API\nModel: {self.settings.openai_model}"
            if self.engine.ai_provider.is_configured
            else "Provider: OfflineProvider (Local skills only)\nModel: None (set OPENAI_API_KEY)"
        )
        self.ai_info_label = QLabel(provider_desc)
        self.ai_info_label.setObjectName("monoBlock")
        self.ai_info_label.setWordWrap(True)

        self.task_label = QLabel("Current Task: Idle")
        self.task_label.setObjectName("monoBlock")
        self.task_label.setWordWrap(True)

        net_title = QLabel("NETWORK & VOICE")
        net_title.setObjectName("subSectionTitle")
        self.net_detail_label = QLabel("Network: Checking…")
        self.net_detail_label.setObjectName("monoBlock")
        self.net_detail_label.setWordWrap(True)

        self.voice_detail_label = QLabel(
            f'Voice: Standby\nWake Phrase: "{self.settings.wake_phrase}"\n'
            f"TTS: {self.settings.tts_rate} wpm @ {self.settings.tts_volume:.1f}"
        )
        self.voice_detail_label.setObjectName("monoBlock")
        self.voice_detail_label.setWordWrap(True)

        right_layout.addWidget(right_header)
        right_layout.addWidget(self.cpu_label)
        right_layout.addWidget(self.cpu_bar)
        right_layout.addWidget(self.ram_label)
        right_layout.addWidget(self.ram_bar)
        right_layout.addWidget(self.disk_label)
        right_layout.addWidget(self.disk_bar)
        right_layout.addWidget(proc_title)
        right_layout.addWidget(self.proc_label)
        right_layout.addWidget(ai_title)
        right_layout.addWidget(self.ai_info_label)
        right_layout.addWidget(self.task_label)
        right_layout.addWidget(net_title)
        right_layout.addWidget(self.net_detail_label)
        right_layout.addWidget(self.voice_detail_label)
        right_layout.addStretch(1)

        body_layout.addWidget(left_panel, 4)
        body_layout.addWidget(center_panel, 5)
        body_layout.addWidget(right_panel, 3)

        # --- BOTTOM COMMAND INTERFACE ---
        cmd_bar = QWidget()
        cmd_bar.setObjectName("commandBar")
        cmd_layout = QHBoxLayout(cmd_bar)
        cmd_layout.setContentsMargins(14, 10, 14, 10)
        cmd_layout.setSpacing(10)

        self.rec_dot = QLabel("●")
        self.rec_dot.setObjectName("recDotOff")

        self.voice_toggle = QCheckBox("MIC")
        self.voice_toggle.toggled.connect(self._toggle_voice)

        self.input = QLineEdit()
        self.input.setPlaceholderText("Enter command or query for JARVIS…")
        self.input.returnPressed.connect(self._submit_text)

        send = QPushButton("TRANSMIT")
        send.clicked.connect(self._submit_text)

        clear_btn = QPushButton("CLEAR")
        clear_btn.setObjectName("secondaryBtn")
        clear_btn.clicked.connect(self._clear_conversation)

        cmd_layout.addWidget(self.rec_dot)
        cmd_layout.addWidget(self.voice_toggle)
        cmd_layout.addWidget(self.input, 1)
        cmd_layout.addWidget(send)
        cmd_layout.addWidget(clear_btn)

        root_layout.addWidget(top_bar)
        root_layout.addLayout(body_layout, 1)
        root_layout.addWidget(cmd_bar)

        self.setCentralWidget(root)

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow {
                background: #020409;
                color: #fff7d6;
                font-family: "Segoe UI", Arial, sans-serif;
            }
            #topBar, #leftPanel, #centerPanel, #rightPanel, #commandBar {
                background: rgba(6, 11, 20, 0.88);
                border: 1px solid rgba(255, 194, 71, 0.22);
                border-radius: 14px;
            }
            #leftPanel { min-width: 310px; }
            #rightPanel { min-width: 280px; }
            #centerPanel {
                background: rgba(2, 4, 9, 0.94);
                border: 1px solid rgba(255, 194, 71, 0.30);
            }
            #title {
                font-size: 22px;
                font-weight: 700;
                letter-spacing: 7px;
                color: #fff7d6;
            }
            #subtitle {
                font-size: 9px;
                letter-spacing: 2px;
                color: rgba(255, 194, 71, 0.78);
            }
            #clockLabel {
                font-family: "Consolas", "Courier New", monospace;
                font-size: 13px;
                font-weight: 600;
                color: #ffe5a3;
                letter-spacing: 1px;
            }
            #stateBadge, #badgeOk, #badgeWarn, #badgeNeutral {
                border-radius: 10px;
                padding: 5px 10px;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1.2px;
            }
            #stateBadge {
                background: rgba(255, 194, 71, 0.14);
                border: 1px solid rgba(255, 194, 71, 0.50);
                color: #ffc247;
            }
            #badgeOk {
                background: rgba(74, 222, 128, 0.12);
                border: 1px solid rgba(74, 222, 128, 0.40);
                color: #86efac;
            }
            #badgeWarn {
                background: rgba(255, 122, 0, 0.14);
                border: 1px solid rgba(255, 122, 0, 0.45);
                color: #ffb86c;
            }
            #badgeNeutral {
                background: rgba(255, 194, 71, 0.08);
                border: 1px solid rgba(255, 194, 71, 0.28);
                color: #ffe5a3;
            }
            #sectionTitle {
                color: #ffc247;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 2.5px;
            }
            #subSectionTitle {
                color: rgba(255, 194, 71, 0.80);
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1.8px;
                margin-top: 2px;
            }
            #metaLabel, #metricLabel {
                color: #ffe5a3;
                font-size: 11px;
            }
            #monoBlock {
                background: rgba(3, 6, 12, 0.85);
                border: 1px solid rgba(255, 194, 71, 0.16);
                border-radius: 8px;
                padding: 7px 9px;
                color: rgba(255, 247, 214, 0.82);
                font-family: "Consolas", "Courier New", monospace;
                font-size: 11px;
            }
            #quickBtn {
                background: rgba(255, 194, 71, 0.07);
                border: 1px solid rgba(255, 194, 71, 0.26);
                border-radius: 8px;
                padding: 5px 6px;
                font-size: 10px;
                font-weight: 600;
                color: #ffe5a3;
            }
            #quickBtn:hover {
                background: rgba(255, 194, 71, 0.20);
                border-color: #ffc247;
            }
            #recentList {
                background: rgba(3, 6, 12, 0.85);
                border: 1px solid rgba(255, 194, 71, 0.16);
                border-radius: 8px;
                color: #ffe5a3;
                font-size: 11px;
                padding: 2px;
            }
            #recentList::item:hover {
                background: rgba(255, 194, 71, 0.15);
            }
            #chatScroll {
                border: 1px solid rgba(255, 194, 71, 0.18);
                border-radius: 10px;
                background: #03060c;
            }
            QScrollArea > QWidget > QWidget {
                background: #03060c;
            }
            #orbFooter {
                background: rgba(6, 11, 20, 0.85);
                border: 1px solid rgba(255, 194, 71, 0.20);
                border-radius: 12px;
            }
            #status {
                color: #ffc247;
                font-size: 12px;
                font-weight: 600;
                letter-spacing: 1px;
            }
            #recDotOff {
                color: rgba(255, 194, 71, 0.30);
                font-size: 13px;
            }
            #recDotOn {
                color: #ff4d4d;
                font-size: 13px;
            }
            QCheckBox {
                color: #ffe5a3;
                font-weight: 700;
                font-size: 11px;
                letter-spacing: 1px;
            }
            QLineEdit {
                background: #03060c;
                border: 1px solid rgba(255, 194, 71, 0.30);
                border-radius: 10px;
                padding: 10px 14px;
                color: #fff7d6;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 1px solid #ffc247;
            }
            QPushButton {
                background: rgba(255, 122, 0, 0.26);
                color: #fff7d6;
                border: 1px solid #ffc247;
                border-radius: 10px;
                padding: 10px 18px;
                font-weight: 700;
                font-size: 11px;
                letter-spacing: 1.2px;
            }
            QPushButton:hover {
                background: rgba(255, 194, 71, 0.34);
            }
            #secondaryBtn {
                background: rgba(255, 194, 71, 0.08);
                border: 1px solid rgba(255, 194, 71, 0.32);
                color: #ffe5a3;
            }
            #secondaryBtn:hover {
                background: rgba(255, 194, 71, 0.18);
            }
            """
        )

    def _update_clock(self) -> None:
        now = datetime.now()
        self.clock_label.setText(now.strftime("%H:%M:%S  |  %a %d %b %Y").upper())

    def _refresh_telemetry(self) -> None:
        if self._is_closing or self._telemetry_in_flight:
            return
        self._telemetry_in_flight = True
        worker = TelemetryWorker()
        worker.signals.updated.connect(self._apply_telemetry)
        self.pool.start(worker)

    @Slot(dict)
    def _apply_telemetry(self, data: dict) -> None:
        self._telemetry_in_flight = False
        if self._is_closing:
            return

        cpu = float(data["cpu"])
        ram_pct = float(data["ram_pct"])
        ram_used = float(data["ram_used_gb"])
        ram_total = float(data["ram_total_gb"])
        disk_pct = float(data["disk_pct"])

        self.cpu_label.setText(f"CPU: {cpu:.0f}%")
        self.cpu_bar.set_value(cpu)

        self.ram_label.setText(f"RAM: {ram_pct:.0f}% ({ram_used:.1f} / {ram_total:.1f} GB)")
        self.ram_bar.set_value(ram_pct)

        self.disk_label.setText(f"DISK: {disk_pct:.0f}%")
        self.disk_bar.set_value(disk_pct)

        proc_lines = [f"Total PIDs: {data['proc_count']}"]
        for name, mp in data["top_procs"]:
            proc_lines.append(f"• {name[:20]} ({mp:.1f}%)")
        self.proc_label.setText("\n".join(proc_lines))

        if data["net_online"]:
            ifaces = ", ".join(data["net_ifaces"]) or "Active"
            self.net_badge.setText("NET: ONLINE")
            self.net_badge.setObjectName("badgeOk")
            self.net_detail_label.setText(f"Network: Online ({ifaces})")
        else:
            self.net_badge.setText("NET: OFFLINE")
            self.net_badge.setObjectName("badgeWarn")
            self.net_detail_label.setText("Network: Offline")

        # Re-polish badge style when objectName changes
        self.net_badge.style().unpolish(self.net_badge)
        self.net_badge.style().polish(self.net_badge)

    def _set_orb_state(self, state: str) -> None:
        self.orb.set_state(state)
        self.waveform.set_state(state)
        self.state_badge.setText(f"STATE: {state.upper()}")

    def _submit_text(self) -> None:
        text = self.input.text().strip()
        if not text:
            return
        self.input.clear()
        self._process_user_text(text)

    def _process_user_text(self, text: str) -> None:
        if self._is_closing:
            return
        self._add_message("YOU", text, assistant=False)
        self._record_recent_command(text)

        self._active_tasks += 1
        self._current_task_text = text[:48] + ("…" if len(text) > 48 else "")
        self.task_label.setText(f"Current Task: {self._current_task_text}")
        self._set_status("Thinking…")
        self._set_orb_state("thinking")

        worker = CommandWorker(self.engine, text)
        worker.signals.result.connect(self._assistant_response)
        worker.signals.error.connect(self._worker_error)
        self.pool.start(worker)

    def _record_recent_command(self, text: str) -> None:
        self.recent_list.insertItem(0, text)
        while self.recent_list.count() > 8:
            self.recent_list.takeItem(self.recent_list.count() - 1)

    def _on_recent_clicked(self, item) -> None:
        self.input.setText(item.text())
        self.input.setFocus()

    @Slot(str)
    def _assistant_response(self, response: str) -> None:
        if self._is_closing:
            return
        self._active_tasks = max(0, self._active_tasks - 1)
        if self._active_tasks == 0:
            self.task_label.setText("Current Task: Idle")
        self._add_message(self.settings.assistant_name, response, assistant=True)
        if self.voice_toggle.isChecked():
            self._set_orb_state("speaking")
            self._set_status("Speaking")
            self.voice.speak(response)
            QTimer.singleShot(1600, self._return_to_idle_if_ready)
        elif self._active_tasks == 0:
            self._set_orb_state("idle")
            self.orb.trigger_pulse()
            self._set_status("Ready")

    def _return_to_idle_if_ready(self) -> None:
        if self._is_closing or self._active_tasks > 0:
            return
        self._set_orb_state("idle")
        self._set_status("Ready")

    @Slot(str)
    def _worker_error(self, error: str) -> None:
        if self._is_closing:
            return
        self._active_tasks = max(0, self._active_tasks - 1)
        if self._active_tasks == 0:
            self.task_label.setText("Current Task: Error")
            self._set_orb_state("error")
        self._set_status("Error")
        self._add_message(
            self.settings.assistant_name,
            f"Something went wrong: {error}",
            assistant=True,
        )

    def _add_message(self, sender: str, text: str, assistant: bool) -> None:
        safe_sender = html.escape(sender)
        safe_text = html.escape(text).replace("\n", "<br>")
        bubble = QLabel(f"<b>{safe_sender}</b><br>{safe_text}")
        bubble.setWordWrap(True)
        bubble.setTextFormat(Qt.RichText)
        bubble.setOpenExternalLinks(False)
        bubble.setTextInteractionFlags(Qt.TextSelectableByMouse)
        bubble.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        bubble.setFont(QFont("Segoe UI", 10))
        bubble.setMaximumWidth(420)

        row_widget = QWidget()
        row_layout = QHBoxLayout(row_widget)
        row_layout.setContentsMargins(0, 0, 0, 0)

        if assistant:
            bubble.setStyleSheet(
                "background:rgba(12, 18, 32, 0.92);border:1px solid rgba(255, 194, 71, 0.28);"
                "border-radius:10px;padding:10px;color:#fff7d6;"
            )
            row_layout.addWidget(bubble, 1)
            row_layout.addStretch(0)
        else:
            bubble.setStyleSheet(
                "background:rgba(255, 122, 0, 0.16);border:1px solid rgba(255, 194, 71, 0.50);"
                "border-radius:10px;padding:10px;color:#ffffff;"
            )
            row_layout.addStretch(0)
            row_layout.addWidget(bubble, 1)

        self.messages_layout.addWidget(row_widget)
        self._message_count += 1
        self.memory_label.setText(
            f"Session: {self._message_count} messages • 5 Local Skills"
        )
        QTimer.singleShot(0, self._scroll_to_bottom)

    def _clear_conversation(self) -> None:
        while self.messages_layout.count():
            item = self.messages_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.recent_list.clear()
        self._message_count = 0
        self.memory_label.setText("Session: 0 messages • 5 Local Skills")

    def _scroll_to_bottom(self) -> None:
        if self._is_closing:
            return
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    @Slot(bool)
    def _toggle_voice(self, enabled: bool) -> None:
        self.rec_dot.setObjectName("recDotOn" if enabled else "recDotOff")
        self.rec_dot.style().unpolish(self.rec_dot)
        self.rec_dot.style().polish(self.rec_dot)
        if enabled:
            self.voice.start()
        else:
            self.voice.stop()

    @Slot(str)
    def _handle_voice_command(self, command: str) -> None:
        if not self._is_closing:
            self._process_user_text(command)

    @Slot(str)
    def _handle_async_message(self, message: str) -> None:
        if self._is_closing:
            return
        self._add_message(self.settings.assistant_name, message, assistant=True)
        self.orb.trigger_pulse()
        if self.voice_toggle.isChecked():
            self.voice.speak(message)

    @Slot(str)
    def _set_status(self, status: str) -> None:
        if self._is_closing:
            return
        self.status_label.setText(status)
        self.voice_detail_label.setText(
            f"Voice: {status}\n"
            f'Wake Phrase: "{self.settings.wake_phrase}"\n'
            f"TTS: {self.settings.tts_rate} wpm @ {self.settings.tts_volume:.1f}"
        )
        if self._active_tasks == 0:
            lower = status.lower()
            if "awake" in lower:
                self._set_orb_state("listening")
            elif "error" in lower or "unavailable" in lower:
                self._set_orb_state("error")
            elif "listening for" in lower or "standby" in lower or "ready" in lower:
                self._set_orb_state("idle")

    def closeEvent(self, event) -> None:
        self._is_closing = True
        self._clock_timer.stop()
        self._telemetry_timer.stop()
        self.engine.on_async_message = None
        self.voice.shutdown()
        self.orb.shutdown()
        self.pool.waitForDone(500)
        super().closeEvent(event)
