from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

logger = logging.getLogger(__name__)

_STATE_TO_JS = {
    "idle": "IDLE",
    "listening": "LISTENING",
    "thinking": "THINKING",
    "processing": "PROCESSING",
    "speaking": "RESPONDING",
    "responding": "RESPONDING",
    "error": "ERROR",
}

_DEFAULT_ORB_HTML = (
    Path(__file__).resolve().parents[3] / "assets" / "orb" / "jarvis_orb.html"
)


class JarvisOrb(QWidget):
    """Custom Three.js / WebGL JARVIS Neural Core orb hosted in QWebEngineView."""

    def __init__(
        self,
        parent: QWidget | None = None,
        orb_html_path: Path | None = None,
    ) -> None:
        super().__init__(parent)
        self.setMinimumSize(340, 340)

        self._state = "idle"
        self._audio_level = 0.0
        self._paused = False
        self._loaded = False
        self._web_view = None
        self._orb_path = orb_html_path or _DEFAULT_ORB_HTML

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._init_web_view(layout)

    @property
    def state(self) -> str:
        return self._state

    @property
    def audio_level(self) -> float:
        return self._audio_level

    def _init_web_view(self, layout: QVBoxLayout) -> None:
        if (
            os.getenv("QT_QPA_PLATFORM", "").lower() == "offscreen"
            or QGuiApplication.platformName() == "offscreen"
        ):
            self._add_fallback(layout, "J.A.R.V.I.S. Neural Core (Offscreen)")
            return

        if not self._orb_path.exists():
            logger.error("Custom orb asset not found: %s", self._orb_path)
            self._add_fallback(layout, "Orb asset missing")
            return

        try:
            from PySide6.QtWebEngineCore import QWebEngineSettings
            from PySide6.QtWebEngineWidgets import QWebEngineView
        except Exception:
            logger.exception("PySide6 WebEngine is unavailable")
            self._add_fallback(layout, "WebEngine unavailable")
            return

        view = QWebEngineView(self)
        view.setContextMenuPolicy(Qt.NoContextMenu)

        page = view.page()
        page.setBackgroundColor(QColor("#020409"))

        settings = view.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)

        view.loadFinished.connect(self._on_load_finished)
        url = QUrl.fromLocalFile(str(self._orb_path.resolve()))
        url.setQuery("embed=1")
        view.load(url)

        layout.addWidget(view)
        self._web_view = view

    def _add_fallback(self, layout: QVBoxLayout, message: str) -> None:
        label = QLabel(message, self)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet(
            "background: #020409; color: #ffc247; border: 1px solid rgba(255, 194, 71, 0.25);"
            "border-radius: 16px; font-size: 13px;"
        )
        layout.addWidget(label)

    def _on_load_finished(self, ok: bool) -> None:
        self._loaded = ok
        if not ok:
            logger.warning("Failed to load custom orb HTML: %s", self._orb_path)
            return
        self._run_js("window.jarvisOrb && window.jarvisOrb.setEmbeddedMode(true);")
        self._sync_state_to_js()
        if self._paused:
            self._run_js("window.jarvisOrb && window.jarvisOrb.setPaused(true);")

    def _run_js(self, script: str) -> None:
        if self._web_view is not None and self._loaded:
            self._web_view.page().runJavaScript(script)

    def _sync_state_to_js(self) -> None:
        js_state = _STATE_TO_JS.get(self._state, "IDLE")
        self._run_js(f"window.jarvisOrb && window.jarvisOrb.setState({json.dumps(js_state)});")

    def set_active(self, active: bool) -> None:
        """Backward-compatible API used by MainWindow."""
        self.set_state("thinking" if active else "idle")

    def set_state(self, state: str) -> None:
        normalized = state.strip().lower()
        if normalized not in _STATE_TO_JS:
            normalized = "idle"
        if normalized == self._state:
            return
        self._state = normalized
        self._sync_state_to_js()

    def set_audio_level(self, level: float) -> None:
        clamped = max(0.0, min(1.0, float(level)))
        self._audio_level = clamped
        self._run_js(f"window.jarvisOrb && window.jarvisOrb.setAudioLevel({clamped:.3f});")

    def trigger_pulse(self) -> None:
        self._run_js("window.jarvisOrb && window.jarvisOrb.triggerPulse();")

    def set_paused(self, paused: bool) -> None:
        self._paused = bool(paused)
        self._run_js(
            f"window.jarvisOrb && window.jarvisOrb.setPaused({str(self._paused).lower()});"
        )

    def hideEvent(self, event) -> None:
        self.set_paused(True)
        super().hideEvent(event)

    def showEvent(self, event) -> None:
        self.set_paused(False)
        super().showEvent(event)

    def shutdown(self) -> None:
        if self._web_view is not None:
            self._loaded = False
            self._web_view.stop()
            self._web_view.setPage(None)
            self._web_view.deleteLater()
            self._web_view = None
