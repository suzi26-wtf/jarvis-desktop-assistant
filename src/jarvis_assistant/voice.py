from __future__ import annotations

import logging
import queue
import threading
from collections.abc import Callable

import pyttsx3
import speech_recognition as sr

from jarvis_assistant.config import Settings

logger = logging.getLogger(__name__)


class VoiceService:
    def __init__(
        self,
        settings: Settings,
        on_command: Callable[[str], None],
        on_status: Callable[[str], None],
    ) -> None:
        self.settings = settings
        self.on_command = on_command
        self.on_status = on_status

        self._recognizer = sr.Recognizer()
        self._recognizer.dynamic_energy_threshold = True
        self._recognizer.pause_threshold = 0.6

        self._stop_event = threading.Event()
        self._listen_thread: threading.Thread | None = None

        self._tts_queue: queue.Queue[tuple[str, threading.Event | None] | None] = queue.Queue()
        self._tts_thread: threading.Thread | None = None
        self._tts_lock = threading.Lock()

    @property
    def running(self) -> bool:
        return bool(self._listen_thread and self._listen_thread.is_alive())

    def start(self) -> None:
        if self.running:
            return
        self._stop_event.clear()
        self._ensure_tts_worker()
        self._listen_thread = threading.Thread(
            target=self._listen_loop,
            name="jarvis-voice-listen",
            daemon=True,
        )
        self._listen_thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._clear_tts_queue()
        self.on_status("Voice standby")

    def shutdown(self) -> None:
        """Stop listening and cleanly terminate the dedicated TTS worker."""
        self.stop()
        if self._tts_thread and self._tts_thread.is_alive():
            self._tts_queue.put(None)
            self._tts_thread.join(timeout=1.5)

    def speak(self, text: str) -> None:
        cleaned = text.strip()
        if not cleaned:
            return
        self._ensure_tts_worker()
        self._tts_queue.put((cleaned, None))

    def _speak_and_wait(self, text: str, timeout: float = 5.0) -> None:
        cleaned = text.strip()
        if not cleaned:
            return
        self._ensure_tts_worker()
        done = threading.Event()
        self._tts_queue.put((cleaned, done))
        done.wait(timeout=timeout)

    def _ensure_tts_worker(self) -> None:
        with self._tts_lock:
            if self._tts_thread and self._tts_thread.is_alive():
                return
            self._tts_thread = threading.Thread(
                target=self._tts_loop,
                name="jarvis-tts",
                daemon=True,
            )
            self._tts_thread.start()

    def _clear_tts_queue(self) -> None:
        while True:
            try:
                item = self._tts_queue.get_nowait()
            except queue.Empty:
                break
            if item is not None and item[1] is not None:
                item[1].set()
            self._tts_queue.task_done()

    def _tts_loop(self) -> None:
        engine = None
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", self.settings.tts_rate)
            engine.setProperty("volume", self.settings.tts_volume)
        except Exception:
            logger.exception("TTS engine initialization failed")

        while True:
            item = self._tts_queue.get()
            if item is None:
                self._tts_queue.task_done()
                break

            text, done_event = item
            try:
                if engine is not None:
                    engine.say(text)
                    engine.runAndWait()
            except Exception:
                logger.exception("Text-to-speech playback failed")
            finally:
                if done_event is not None:
                    done_event.set()
                self._tts_queue.task_done()

        if engine is not None:
            try:
                engine.stop()
            except Exception:
                logger.debug("TTS engine stop raised during shutdown", exc_info=True)

    def _open_microphone(self) -> sr.Microphone | None:
        try:
            return sr.Microphone()
        except AttributeError:
            logger.warning("PyAudio is not installed; microphone input unavailable")
            self.on_status("Microphone unavailable (install PyAudio)")
        except OSError:
            logger.warning("No audio input device found")
            self.on_status("No microphone detected")
        except Exception:
            logger.exception("Microphone initialization failed")
            self.on_status("Microphone unavailable")
        return None

    def _listen_loop(self) -> None:
        microphone = self._open_microphone()
        if microphone is None:
            return

        self.on_status(f'Listening for "{self.settings.wake_phrase}"')

        try:
            with microphone as source:
                self._recognizer.adjust_for_ambient_noise(source, duration=0.8)
        except Exception:
            logger.exception("Ambient-noise calibration failed")

        while not self._stop_event.is_set():
            try:
                with microphone as source:
                    audio = self._recognizer.listen(
                        source,
                        timeout=self.settings.listen_timeout,
                        phrase_time_limit=self.settings.phrase_time_limit,
                    )
                if self._stop_event.is_set():
                    break

                phrase = self._recognizer.recognize_google(audio).strip()
                if not phrase:
                    continue
                logger.info("Voice heard: %s", phrase)

                wake = self.settings.wake_phrase
                lower_phrase = phrase.lower()

                if not wake:
                    self.on_command(phrase)
                    continue

                if wake in lower_phrase:
                    idx = lower_phrase.find(wake)
                    inline_command = phrase[idx + len(wake) :].strip(" ,.:;!?")
                    if inline_command:
                        self.on_command(inline_command)
                    else:
                        self.on_status("Awake — listening for command")
                        self._speak_and_wait("What can I help you with?")
                        if not self._stop_event.is_set():
                            command = self._listen_for_command(microphone)
                            if command and not self._stop_event.is_set():
                                self.on_command(command)

                    if not self._stop_event.is_set():
                        self.on_status(f'Listening for "{wake}"')
            except sr.WaitTimeoutError:
                continue
            except sr.UnknownValueError:
                continue
            except sr.RequestError:
                logger.exception("Speech recognition service unavailable")
                self.on_status("Speech service unavailable")
                self._stop_event.wait(3)
            except Exception:
                logger.exception("Unexpected voice loop error")
                self.on_status("Voice error")
                self._stop_event.wait(1)

    def _listen_for_command(self, microphone: sr.Microphone) -> str | None:
        try:
            with microphone as source:
                audio = self._recognizer.listen(
                    source,
                    timeout=self.settings.listen_timeout,
                    phrase_time_limit=self.settings.phrase_time_limit,
                )
            command = self._recognizer.recognize_google(audio).strip()
            return command or None
        except sr.WaitTimeoutError:
            self.speak("I didn't hear a command.")
        except sr.UnknownValueError:
            self.speak("I couldn't understand that.")
        except sr.RequestError:
            self.speak("The speech recognition service is unavailable.")
        return None
