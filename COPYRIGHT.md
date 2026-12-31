# Copyright & Ownership

**Project:** JARVIS Desktop Assistant  
**Creator & Primary Owner:** Sujal Boda  
**Copyright:** © 2026 Sujal Boda

---

## 1. Independently Authored & Original Contributions (Sujal Boda)

**Copyright © 2026 Sujal Boda**  
All rights in the following original works, visual systems, architecture rewrites, and documentation are owned by **Sujal Boda**:

### Independently Created Systems & Assets
- **S.U.Z.I. V4 Neural Core 3D WebGL/GLSL Orb**: `assets/orb/jarvis_orb.html`
- **Holographic HUD Widgets** (`HolographicCanvas`, `TelemetryBar`, `VoiceWaveformWidget`): `src/jarvis_assistant/ui/hud_widgets.py`
- **Original 1920×1080 Application Screenshots**:
  - `docs/screenshots/jarvis-main-hud.png`
  - `docs/screenshots/jarvis-ai-conversation.png`
  - `docs/screenshots/jarvis-voice-listening.png`
  - `docs/screenshots/jarvis-system-interface.png`
  - `docs/screenshots/jarvis-orb-states.png`
- **Original Test Suites**: `tests/test_ai.py`, `tests/test_ui_and_voice.py`
- **Original Project Documentation**: `README.md`, `COPYRIGHT.md`

### Completely Rewritten Modules
- **WebGL Orb Host & State/Audio Bridge**: `src/jarvis_assistant/ui/orb.py`
- **3-Column Holographic Command Centre HUD & Off-Thread Telemetry**: `src/jarvis_assistant/ui/main_window.py`

### Original Modifications & Enhancements
- **AI Provider Resilience & History Interface**: `src/jarvis_assistant/ai.py`
- **Safe Config Parsing & Model Defaults**: `src/jarvis_assistant/config.py`, `.env.example`
- **Single-Thread TTS Queue & Wake-Word Pipeline**: `src/jarvis_assistant/voice.py`
- **Logging Fallback Guard**: `src/jarvis_assistant/logging_config.py`
- **Config Validation Tests**: `tests/test_config.py`

---

## 2. Remaining Upstream-Owned Files (MIT License)

The following files originate from the upstream MIT-licensed base project (`Copyright (c) 2026 Suhail Gamieldien`, see [LICENSE](LICENSE)):

- `src/jarvis_assistant/__init__.py`
- `src/jarvis_assistant/__main__.py`
- `src/jarvis_assistant/app.py`
- `src/jarvis_assistant/engine.py`
- `src/jarvis_assistant/models.py`
- `src/jarvis_assistant/router.py`
- `src/jarvis_assistant/skills/__init__.py`
- `src/jarvis_assistant/skills/base.py`
- `src/jarvis_assistant/skills/datetime_skill.py`
- `src/jarvis_assistant/skills/launch_skill.py`
- `src/jarvis_assistant/skills/search_skill.py`
- `src/jarvis_assistant/skills/system_skill.py`
- `src/jarvis_assistant/skills/timer_skill.py`
- `src/jarvis_assistant/ui/__init__.py`
- `tests/test_datetime_skill.py`
- `tests/test_engine.py`
- `tests/test_router.py`
- `tests/test_timer_skill.py`
- `assets/jarvis.svg`
- `pyproject.toml`
- `.github/workflows/ci.yml`
- `.gitignore`
- `CONTRIBUTING.md`
- `LICENSE`
- `SECURITY.md`

---

## 3. Third-Party Dependencies

Third-party libraries and external assets are not claimed by the project authors and remain governed by their respective licences:

- **Three.js (`v0.170.0`)** — MIT License
- **Tailwind CSS (CDN)** — MIT License
- **Google Fonts (`Orbitron`, `Rajdhani`, `JetBrains Mono`)** — SIL Open Font License 1.1
- **PySide6 / Qt for Python** — LGPLv3 / Commercial
- **OpenAI Python SDK** — Apache-2.0 License
- **psutil** — BSD-3-Clause License
- **SpeechRecognition** — BSD-3-Clause License
- **pyttsx3** — MPL-2.0 License
- **python-dotenv** — BSD-3-Clause License
- **PyAudio** (optional) — MIT License
- **pytest / pytest-cov / ruff** (dev) — MIT License
