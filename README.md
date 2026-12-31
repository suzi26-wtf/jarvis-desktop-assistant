# JARVIS Desktop Assistant

**Created by Sujal Boda** — **Copyright © 2026 Sujal Boda**

A modular, futuristic desktop AI assistant built with Python, PySide6, `QWebEngineView`, and a custom Three.js / WebGL **S.U.Z.I. V4 Neural Core** orb.

JARVIS combines a 3-column holographic command-centre HUD, deterministic local skills, real-time `psutil` system telemetry, optional voice interaction, and OpenAI Responses API fallback.

## Main HUD

![JARVIS Main HUD](docs/screenshots/jarvis-main-hud.png)

## Screenshot Gallery

| AI Conversation | System Telemetry Interface |
|---|---|
| ![JARVIS AI Conversation](docs/screenshots/jarvis-ai-conversation.png) | ![JARVIS System Interface](docs/screenshots/jarvis-system-interface.png) |

| Voice & Microphone Feedback | Orb Active / Speaking State |
|---|---|
| ![JARVIS Voice Interface](docs/screenshots/jarvis-voice-listening.png) | ![JARVIS Orb States](docs/screenshots/jarvis-orb-states.png) |

## Feature Overview

- **Custom 3D Neural Core Orb**: Three.js `0.170.0` + `UnrealBloomPass` + custom GLSL shaders hosted in `QWebEngineView`, synchronized to `idle`, `listening`, `thinking`, `speaking`, and `error` states.
- **3-Column Holographic HUD**:
  - **Left Panel**: Session memory counter, quick-access command chips, clickable recent command history, and HTML-escaped conversation stream.
  - **Center Panel**: Hero 3D JARVIS orb, live status indicator, and animated voice waveform visualizer.
  - **Right Panel**: Real-time `psutil` CPU, RAM, and Disk telemetry bars, active process monitor, AI provider info, current task status, network interface status, and voice configuration.
- **Deterministic Local Skills (`CommandRouter`)**:
  - Time & date (`DateTimeSkill`)
  - Safe allowlisted app & website launching (`LaunchSkill`)
  - Web search (`SearchSkill`)
  - On-demand system status (`SystemSkill`)
  - Non-blocking countdown timers (`TimerSkill`)
- **AI Fallback (`AIProvider`)**: Uses the OpenAI Responses API when `OPENAI_API_KEY` is configured, and gracefully falls back to `OfflineProvider` otherwise.
- **Voice Mode (`VoiceService`)**: Optional wake-phrase detection (`wake up buddy`) via `SpeechRecognition` and dedicated single-thread `pyttsx3` TTS output.

## Technology Stack

- **Language**: Python `3.11+` (`>=3.11,<3.15`)
- **Desktop UI & WebGL Host**: `PySide6` (`PySide6-Widgets`, `PySide6-WebEngine`)
- **3D Orb Engine**: Three.js `0.170.0` + `UnrealBloomPass` + custom GLSL shaders
- **AI Integration**: `openai` Python SDK (Responses API)
- **System Telemetry**: `psutil`
- **Voice I/O**: `SpeechRecognition`, `pyttsx3`, optional `PyAudio`
- **Configuration**: `python-dotenv`
- **Quality & Testing**: `pytest`, `pytest-cov`, `ruff`

## Installation

### 1. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

Core desktop application:

```bash
pip install -e .
```

With development tools (`pytest`, `ruff`):

```bash
pip install -e ".[dev]"
```

With microphone support (`PyAudio`):

```bash
pip install -e ".[voice]"
```

## Configuration

Copy `.env.example` to `.env`:

```powershell
copy .env.example .env
```

Edit `.env` to configure your OpenAI API key and preferences:

```env
# Core
JARVIS_NAME=JARVIS
JARVIS_WAKE_PHRASE=wake up buddy
JARVIS_VOICE_ENABLED=false

# AI
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini

# Voice
JARVIS_TTS_RATE=185
JARVIS_TTS_VOLUME=1.0
JARVIS_LISTEN_TIMEOUT=5
JARVIS_PHRASE_TIME_LIMIT=12

# UI
JARVIS_ALWAYS_ON_TOP=false
```

Never commit `.env` or any API keys.

## Running JARVIS

```bash
jarvis
```

or:

```bash
python -m jarvis_assistant
```

## Testing & Linting

Run unit tests:

```bash
pytest -v
```

Run linter:

```bash
ruff check .
```

## Copyright, Credits & Licences

**Creator & Primary Copyright Holder:** **Sujal Boda** (`Copyright © 2026 Sujal Boda`)

Sujal Boda is the creator and copyright owner of the S.U.Z.I. V4 Neural Core 3D WebGL orb (`assets/orb/jarvis_orb.html`), the 3-column holographic HUD and custom widgets (`src/jarvis_assistant/ui/`), application screenshots (`docs/screenshots/`), stability/AI/voice enhancements, and original tests and documentation.

### Upstream Attribution (MIT)
Core skill-routing scaffolding and initial repository boilerplate are derived from an upstream MIT-licensed project (`Copyright (c) 2026 Suhail Gamieldien`, preserved in [LICENSE](LICENSE)). See [COPYRIGHT.md](COPYRIGHT.md) for the complete file-by-file ownership breakdown.

### Third-Party Dependencies
- **Three.js (`v0.170.0`)** — MIT License
- **Tailwind CSS (CDN)** — MIT License
- **Google Fonts (`Orbitron`, `Rajdhani`, `JetBrains Mono`)** — SIL Open Font License 1.1
- **PySide6 / Qt for Python** — LGPLv3 / Commercial
- **OpenAI Python SDK** — Apache-2.0 License
- **psutil** — BSD-3-Clause License
- **SpeechRecognition** — BSD-3-Clause License
- **pyttsx3** — MPL-2.0 License
- **python-dotenv** — BSD-3-Clause License
