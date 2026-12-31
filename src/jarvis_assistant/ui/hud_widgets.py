from __future__ import annotations

import math

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget


class HolographicCanvas(QWidget):
    """Near-black HUD root canvas with subtle technical grid lines."""

    def paintEvent(self, event) -> None:
        del event
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#020409"))

        pen = QPen(QColor(255, 194, 71, 9), 1)
        painter.setPen(pen)
        step = 36
        w = self.width()
        h = self.height()
        for x in range(0, w, step):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, step):
            painter.drawLine(0, y, w, y)


class TelemetryBar(QWidget):
    """Thin holographic progress bar with gold/amber gradient."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._value = 0.0
        self.setFixedHeight(8)

    def set_value(self, percent: float) -> None:
        clamped = max(0.0, min(100.0, float(percent)))
        if abs(clamped - self._value) >= 0.2:
            self._value = clamped
            self.update()

    def paintEvent(self, event) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect().adjusted(0, 1, 0, -1)
        painter.setPen(QPen(QColor(255, 194, 71, 45), 1))
        painter.setBrush(QColor(10, 16, 28, 200))
        painter.drawRoundedRect(rect, 3, 3)

        fill_w = int((rect.width() - 2) * (self._value / 100.0))
        if fill_w > 0:
            fill_rect = rect.adjusted(1, 1, -(rect.width() - 1 - fill_w), -1)
            grad = QLinearGradient(fill_rect.left(), 0, fill_rect.right(), 0)
            if self._value >= 85.0:
                grad.setColorAt(0.0, QColor("#ff7a00"))
                grad.setColorAt(1.0, QColor("#ff3b30"))
            else:
                grad.setColorAt(0.0, QColor("#9e3604"))
                grad.setColorAt(0.65, QColor("#ff7a00"))
                grad.setColorAt(1.0, QColor("#ffc247"))
            painter.setPen(Qt.NoPen)
            painter.setBrush(grad)
            painter.drawRoundedRect(fill_rect, 2, 2)


class VoiceWaveformWidget(QWidget):
    """Animated gold/amber audio-reactive waveform synced to JARVIS state."""

    def __init__(self, bar_count: int = 28, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._bar_count = bar_count
        self._phase = 0.0
        self._state = "idle"
        self._audio_level = 0.0
        self.setFixedHeight(38)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(40)

    def set_state(self, state: str) -> None:
        self._state = state.strip().lower()
        self.update()

    def set_audio_level(self, level: float) -> None:
        self._audio_level = max(0.0, min(1.0, float(level)))

    def _tick(self) -> None:
        speed = {
            "idle": 0.08,
            "listening": 0.18,
            "thinking": 0.24,
            "speaking": 0.30,
            "error": 0.35,
        }.get(self._state, 0.10)
        self._phase = (self._phase + speed) % (math.pi * 200)
        self.update()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def showEvent(self, event) -> None:
        if not self._timer.isActive():
            self._timer.start(40)
        super().showEvent(event)

    def paintEvent(self, event) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        mid_y = h / 2.0

        # Subtle center baseline
        painter.setPen(QPen(QColor(255, 194, 71, 32), 1))
        painter.drawLine(8, int(mid_y), w - 8, int(mid_y))

        usable_w = max(40, w - 16)
        step = usable_w / self._bar_count
        bar_w = max(2.0, step * 0.48)

        amp_base = {
            "idle": 0.16,
            "listening": 0.55,
            "thinking": 0.42,
            "speaking": 0.78,
            "error": 0.65,
        }.get(self._state, 0.16)
        amp = min(1.0, amp_base + self._audio_level * 0.65)

        for i in range(self._bar_count):
            norm = (i / max(1, self._bar_count - 1)) * 2.0 - 1.0
            envelope = max(0.18, 1.0 - norm * norm)
            wave = 0.5 + 0.5 * math.sin(self._phase + i * 0.55)
            bar_h = max(3.0, (h - 8) * amp * envelope * (0.28 + 0.72 * wave))

            x = 8 + i * step + (step - bar_w) * 0.5
            y = mid_y - bar_h / 2.0

            if self._state == "error":
                color = QColor(255, 92, 64, 210)
            elif self._state in {"listening", "speaking"}:
                color = QColor(255, 194, 71, 220)
            elif self._state == "thinking":
                color = QColor(255, 145, 28, 200)
            else:
                color = QColor(255, 194, 71, 110)

            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(int(x), int(y), int(bar_w), int(bar_h), 1.5, 1.5)
