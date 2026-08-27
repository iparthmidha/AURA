# AURA — Approved V1 Tech Stack

This document establishes the permanent, locked technical baseline for AURA V1. It defines the approved programming languages, frameworks, runtimes, libraries, and architectural separation boundaries. Future implementation agents must adhere strictly to these choices and must not substitute alternatives without explicit user approval.

---

## 1. Document Authority & Hierarchy

When making implementation decisions, agents must observe the following authority relationships:

```
 ┌─────────────────────────────────────────────────────────────┐
 │ 1. PRD.md (Product Source of Truth)                         │
 │    Defines behavior, scope, permissions, safety, privacy.   │
 ├─────────────────────────────────────────────────────────────┤
 │ 2. DESIGN.md (Visual Design-Language Source of Truth)       │
 │    Defines tokens, typography, colors, spacing, restraint.  │
 ├─────────────────────────────────────────────────────────────┤
 │ 3. TECH_STACK.md (Approved Technology Source of Truth)      │
 │    Defines locked runtimes, libraries, engines, and tools.  │
 ├─────────────────────────────────────────────────────────────┤
 │ 4. AGENTS.md (Engineering Execution Source of Truth)        │
 │    Defines engineering workflows, rules, and boundaries.    │
 ├─────────────────────────────────────────────────────────────┤
 │ 5. README.md (Human-Facing Overview & Setup Guide)          │
 │    General documentation; never overrides 1, 2, 3, or 4.    │
 └─────────────────────────────────────────────────────────────┘
```

If a proposed implementation requires a technology that conflicts with `TECH_STACK.md`, the agent must **STOP** and request explicit approval.

---

## 2. Approved V1 Technology Baseline

### Platform
* **Target Operating System:** Windows 11 (64-bit / x64).

### Runtime & Project Management
* **Programming Language & Runtime:** Python 3.12.x.
* **Environment & Package Manager:** `uv`.
* **Dependency Specification Manifest:** `pyproject.toml`.
* **Reproducible Dependency Lockfile:** `uv.lock`.

### Desktop UI Layer
* **GUI Framework:** PySide6 (Qt for Python).
* **UI Architecture:** Qt Quick / QML.
* **Typographic Strategy:**
  * Primary Font: Inter Variable.
  * Fallback Font: Segoe UI Variable / Windows System Font.
  * Prohibition: Do not bundle, extract, or depend on proprietary Apple font assets.

### Audio Input & Output
* **Audio I/O Library:** `sounddevice`.
* **Windows Audio Driver Backend:** WASAPI (where supported).

### Audio Preprocessing & Acoustic Pipeline
* **Preprocessing Library:** `pywebrtc-audio` (WebRTC Audio Processing wrapper).
* **Required Audio Processing Modules:**
  * Acoustic Echo Cancellation (WebRTC AEC3).
  * Noise Suppression.
  * Automatic Gain Control (AGC).
* **Purpose:** Ensures clean acoustic capture and reliable barge-in detection while AURA is speaking.

### Voice Activity Detection (VAD)
* **Production Engine:** Silero VAD.
* **Inference Runtime:** ONNX Runtime.
* **Execution Target:** CPU.
* **Policy:** Energy/RMS-based detectors may be used exclusively for synthetic unit tests and diagnostics; they must not replace Silero VAD in production.

### Speech-to-Text (STT)
* **Primary Engine:** Google GenAI Cloud Audio Transcription (`google-genai` SDK).
* **Model Checkpoint:** `gemini-3.7-flash`.
* **Audio Format:** 16kHz mono 16-bit PCM WAV (in-memory payload).
* **Offline Fallback Candidate:** `faster-whisper` (`large-v3-turbo` via CTranslate2 runtime).
* **Policy:** Primary transcription utilizes Gemini cloud transcription; completed volatile speech utterances are transmitted over TLS for transcription. Offline fallback is retained for future offline capability but is not loaded during normal cloud operation.

### Primary Intelligence & Conversation Layer
* **Primary Live Conversational Engine:** Google GenAI Live Bidirectional Audio/Text Session (`gemini-3.1-flash-live-preview`) via official `google-genai` SDK.
* **Specialist Reasoning Models:**
  * `LIVE`: `gemini-3.1-flash-live-preview` (Conversational, device control, and tool calling).
  * `FAST`: `gemini-2.5-flash` (Fast classification, lightweight rewriting, quick extraction).
  * `QUALITY`: `gemini-2.5-pro` (High-quality email composition, professional writing, synthesis).
  * `DEEP`: `gemini-2.5-pro` with dynamic thinking/reasoning (Complex analysis).
* **Tool Calling Mechanism:** Native Gemini Function Calling mapped to local typed Pydantic tools.
* **Grounding & Web Information:** Native Gemini Search Grounding where fresh online information is required.
* **Offline Fallback Candidate:** `llama.cpp` / `llama-server` (optional future capability; not a required normal V1 dependency).

### Text-to-Speech (TTS) & Spoken Voice
* **Live Streaming Audio Engine:** Gemini Live native 24kHz PCM audio playback via `sounddevice` with instant barge-in flushing.
* **Locked Voice:** `Aoede` (strictly locked across initial connect, reconnect, deactivate/reactivate, and error recovery).
* **Persona:** Masculine, calm, JARVIS-like acoustic persona.

### Typed Schemas & Parameter Validation
* **Schema & Validation Framework:** Pydantic v2.
* **Application:** All registered tool inputs, outputs, and structured memory entities must use explicit Pydantic models.

### Windows OS Automation
* **Primary Structured UI Automation:** `pywinauto` (Microsoft UI Automation `uia` backend preferred).
* **Native Windows API Wrapper:** `pywin32`.
* **Raw Input Fallback:** Coordinate-based mouse/keyboard simulation is permitted strictly as a fallback when structured UIA/Win32 interfaces are unavailable.

### Browser Automation
* **Browser Automation Framework:** Playwright.
* **API Interface:** Python Async API.
* **Policy:** Selenium or coordinate-based browser clicking is strictly prohibited.

### Screen Capture & Vision
* **Screen Snapping Library:** `mss`.
* **Vision Model:** Gemini Vision (task-scoped, on-demand visual capture only, discarded immediately after analysis; requires explicit user command and cloud transmission permission).

### Persistence & Data Storage
* **Embedded Database Engine:** SQLite.
* **Object-Relational Mapping (ORM):** SQLAlchemy 2.x (async where appropriate).
* **Database Schema Migrations:** Alembic.

### Secrets & Credential Management
* **OS Keyring Integration:** `keyring` (integrating with Windows Credential Manager).
* **Policy:** Secrets and API keys must never be hardcoded or committed to version control.

### System Logging & Auditing
* **Logging Framework:** Python standard library `logging` with `logging.handlers.RotatingFileHandler`.
* **Audit & Diagnostics:** Action audit logs and technical error traces stored locally. Raw audio, transcripts, and credentials must never be written to logs.

### Testing Framework
* **Core Test Runner:** `pytest`.
* **Qt UI Test Integration:** `pytest-qt`.
* **Async Test Support:** `anyio`.

### Packaging & Distribution
* **Standalone Executable Builder:** PyInstaller (portable single-directory distribution `dist/AURA/AURA.exe` with bundled QML assets, migrations, and ONNX models).
* **Windows Installer Generator:** Inno Setup (`installer/AURA.iss`).

### Version Control
* **VCS:** Git & GitHub.

---

## 3. Five-Layer Architecture & Process Topology

AURA organizes system responsibilities into five clean, decoupled layers:

```
 ┌─────────────────────────────────────────────────────────────────────────┐
 │ 1. INPUT LAYER                                                          │
 │    Microphone (sounddevice WASAPI) ──► WebRTC AEC3/NS/AGC ──► Silero VAD │
 │    ──► 16kHz Streaming PCM ──► Gemini Live WebSocket Session             │
 ├─────────────────────────────────────────────────────────────────────────┤
 │ 2. INTELLIGENCE LAYER                                                   │
 │    Gemini Live (gemini-3.1-flash-live-preview)                           │
 │    * Real-time Bidi Streaming   * Specialist Router (FAST/QUALITY/DEEP) │
 │    * 43 Typed Tool Calls        * Native Search Grounding               │
 ├─────────────────────────────────────────────────────────────────────────┤
 │ 3. TOOL & EXECUTION LAYER (Local)                                       │
 │    Typed Pydantic Tools ──► Windows UIA (pywinauto/win32)               │
 │    ──► Browser (Playwright Chrome Profiles) ──► Files / OS Operations   │
 ├─────────────────────────────────────────────────────────────────────────┤
 │ 4. SAFETY LAYER (Local)                                                 │
 │    Authoritative State Engine │ Physical On-Screen Confirmation Dialogs │
 │    Action Outcome Verification │ Global Emergency Stop                  │
 ├─────────────────────────────────────────────────────────────────────────┤
 │ 5. PERSISTENCE LAYER (Local)                                            │
 │    SQLite (Structured Semantic Facts) │ Windows Credential Manager      │
 │    Local Action Audit Logs                                              │
 └─────────────────────────────────────────────────────────────────────────┘
```

### Architectural Separation Objectives:
1. **Zero GUI Freezing:** No cloud API calls, audio processing, or blocking system I/O may run on the Qt UI thread.
2. **Deterministic Tool Gating:** AI models cannot directly execute system actions; all execution passes through typed local tool schemas.
3. **Independent Lifecycles:** Audio, cloud intelligence, and tool execution remain cleanly separated for ease of debugging, maintenance, and learning.

---

## 4. Technology Classification Matrix

| Classification | Technologies | Rules & Constraints |
| :--- | :--- | :--- |
| **PRIMARY LOCKED BASELINE** | • Python 3.12.x<br>• `uv` (`pyproject.toml`, `uv.lock`)<br>• PySide6 + Qt Quick / QML<br>• `sounddevice` (WASAPI)<br>• `pywebrtc-audio`<br>• Silero VAD (ONNX Runtime CPU)<br>• Google GenAI SDK (`google-genai`, `gemini-3.7-flash`)<br>• Pydantic v2<br>• `pywinauto` (UIA backend)<br>• `pywin32`<br>• Playwright (Async API)<br>• `mss`<br>• SQLite + SQLAlchemy 2.x + Alembic<br>• `keyring` (Windows Credential Manager)<br>• `pytest` + `pytest-qt`<br>• PyInstaller + Inno Setup | **Primary V1 baseline.** Built for simplicity, high responsiveness, safety, and maintainability. |
| **OFFLINE / FUTURE FALLBACK** | • `faster-whisper` (`large-v3-turbo` with CTranslate2)<br>• `llama.cpp` (`llama-server`)<br>• Local TTS engines (Qwen3-TTS / Kokoro ONNX)<br>• Third-Party Tool Plugins | Optional offline or deferred capabilities. Retained for future offline capability but not loaded during normal V1 cloud operation. |

---

## 5. Locked Substitution Rules

Implementation agents must strictly follow these substitution constraints:

1. **Python Runtime:** Do not replace Python 3.12 with another runtime (e.g., Node.js, Rust, Go) or a different major Python version without explicit approval.
2. **GUI Layer:** Do not replace PySide6/QML with Electron, React Native Desktop, Tauri, Tkinter, webviews, or browser-hosted interfaces.
3. **Audio Capture:** Do not replace `sounddevice` with PyAudio or direct PortAudio bindings without approval.
4. **VAD Engine:** Do not replace Silero VAD with RMS-only or simple energy thresholds for production voice activity detection.
5. **STT Engine:** Do not replace `faster-whisper` with cloud transcription services or unapproved STT engines.
6. **Local LLM Runtime:** Do not replace `llama.cpp / llama-server` with Ollama, vLLM, or other local inference wrappers without explicit approval.
7. **Local TTS Engine:** Do not replace Qwen3-TTS as the primary local TTS technology without explicit approval.
8. **Browser Automation:** Do not replace Playwright with Selenium or blind coordinate-based mouse automation.
9. **Persistence:** Do not replace SQLite, SQLAlchemy, or Alembic with document stores or alternative databases without approval.
10. **OS Automation:** Do not substitute structured Windows UI Automation (`pywinauto` / `pywin32`) with raw mouse/keyboard coordinate macros as the primary strategy.
11. **Process Coupling:** Do not collapse all ML and audio pipelines into the main GUI process simply to simplify boilerplate.
12. **Model Swapping:** Model weights and checkpoints may be benchmarked and selected without altering the locked wrapper interfaces.

---

## 6. Model Download & Dependency Policy

* **No Premature Downloads:** Model downloads (Whisper weights, GGUF files, TTS models) and CUDA/runtime installations must **NOT** take place during the tech stack definition phase.
* **Explicit Execution:** Dependencies and model checkpoints will be installed and downloaded only during approved, task-specific implementation increments.
