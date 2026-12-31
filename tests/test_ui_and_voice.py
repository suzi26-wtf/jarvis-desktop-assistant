import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel

from jarvis_assistant.ai import OfflineProvider
from jarvis_assistant.config import Settings
from jarvis_assistant.engine import AssistantEngine
from jarvis_assistant.ui.main_window import MainWindow
from jarvis_assistant.voice import VoiceService


def _get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_main_window_escapes_html_in_messages(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    _get_app()
    settings = Settings.from_env()
    engine = AssistantEngine(OfflineProvider())
    window = MainWindow(settings, engine)

    payload = "<img src=x onerror=alert(1)> & 2 < 3"
    window._add_message("YOU", payload, assistant=False)

    last_item = window.messages_layout.itemAt(window.messages_layout.count() - 1)
    row_widget = last_item.widget()
    bubble = row_widget if isinstance(row_widget, QLabel) else row_widget.findChild(QLabel)
    assert isinstance(bubble, QLabel)
    assert "<img src=x" not in bubble.text()
    assert "&lt;img src=x onerror=alert(1)&gt; &amp; 2 &lt; 3" in bubble.text()

    window.close()


def test_orb_state_transitions_and_audio_level(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    _get_app()
    settings = Settings.from_env()
    engine = AssistantEngine(OfflineProvider())
    window = MainWindow(settings, engine)

    assert window.orb.state == "idle"

    window.orb.set_active(True)
    assert window.orb.state == "thinking"

    window.orb.set_active(False)
    assert window.orb.state == "idle"

    for state in ("listening", "thinking", "speaking", "error", "idle"):
        window._set_orb_state(state)
        assert window.orb.state == state
        assert state.upper() in window.state_badge.text()

    window.orb.set_audio_level(1.5)
    assert window.orb.audio_level == 1.0
    window.orb.set_audio_level(-0.2)
    assert window.orb.audio_level == 0.0

    window.close()


def test_hud_telemetry_recent_and_clear(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    _get_app()
    settings = Settings.from_env()
    engine = AssistantEngine(OfflineProvider())
    window = MainWindow(settings, engine)

    window._apply_telemetry(
        {
            "cpu": 24.0,
            "ram_pct": 52.0,
            "ram_used_gb": 8.3,
            "ram_total_gb": 16.0,
            "disk_pct": 61.0,
            "proc_count": 142,
            "top_procs": [("python.exe", 3.5)],
            "net_online": True,
            "net_ifaces": ["Wi-Fi"],
        }
    )
    assert "24%" in window.cpu_label.text()
    assert "52%" in window.ram_label.text()
    assert "142" in window.proc_label.text()
    assert window.net_badge.text() == "NET: ONLINE"

    window._record_recent_command("What time is it?")
    assert window.recent_list.count() == 1
    window._clear_conversation()
    assert window.recent_list.count() == 0
    assert "0 messages" in window.memory_label.text()

    window.close()


def test_voice_service_shutdown_clean(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings = Settings.from_env()
    statuses: list[str] = []
    voice = VoiceService(settings, on_command=lambda _: None, on_status=statuses.append)

    voice.speak("   ")
    voice.stop()
    voice.shutdown()

    assert "Voice standby" in statuses
