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
* **Engine:** `faster-whisper`.
* **Inference Runtime:** CTranslate2.
* **Model Checkpoint:** **BENCHMARK-LOCKED** (selected via empirical latency/accuracy benchmarking on target hardware).
* **Policy:** Transcription must remain local; silent routing to cloud STT services is strictly forbidden.

### Local Language Model (Local LLM)
* **Inference Engine:** `llama.cpp`.
* **Service Architecture:** `llama-server` (HTTP API daemon).
* **Model Checkpoint & Quantization:** **BENCHMARK-LOCKED** (selected via hardware-specific benchmarking).
* **Policy:** The local LLM backend must remain swappable behind a standard interface. `llama.cpp` must not be replaced with Ollama or other wrappers without approval.

### Cloud AI Provider Layer
* **Architecture:** Swappable Provider Adapter Pattern.
* **Initial Cloud Provider:** **BENCHMARK / IMPLEMENTATION DECISION** (Gemini, OpenAI, Anthropic, etc.).
* **Constraint:** No single cloud provider is permanently locked; cloud data boundaries defined in `PRD.md` must be enforced.

### Text-to-Speech (TTS)
* **Primary Local TTS Engine:** Qwen3-TTS.
* **Exact Model & Voice Profile:** **BENCHMARK-LOCKED** (masculine, calm, JARVIS-like acoustic persona).
* **Low-Resource Fallback Engine:** Kokoro ONNX.
* **Policy:** TTS engine implementation must remain modular and replaceable behind standard acoustic interfaces.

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

### Screen Capture
* **Screen Snapping Library:** `mss`.
* **Scope:** Task-scoped, on-demand visual capture only; discarded immediately after analysis.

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

### Packaging & Distribution (Future Milestone)
* **Standalone Executable Builder:** PyInstaller.
* **Windows Installer Generator:** Inno Setup.

### Version Control
* **VCS:** Git & GitHub.

---

## 3. Process & Runtime Separation Architecture

To prevent runtime instability, CUDA/memory contention, and GUI thread blocking, AURA enforces a multi-process boundary:

```
 ┌─────────────────────────────────────────────────────────────┐
 │                   AURA Core / GUI Process                   │
 │           (PySide6 / QML + Tool Orchestration)             │
 └───────────────┬─────────────────────────────┬───────────────┘
                 │ (Async IPC / HTTP / Queue)  │
                 ▼                             ▼
 ┌─────────────────────────────┐ ┌─────────────────────────────┐
 │    Local LLM Subprocess     │ │   Audio Processing Worker   │
 │       (llama-server)        │ │  (Silero VAD + WebRTC AEC3) │
 └─────────────────────────────┘ └──────────────┬──────────────┘
                                                │
                                 ┌──────────────┴──────────────┐
                                 ▼                             ▼
                  ┌─────────────────────────────┐ ┌─────────────────────────────┐
                  │      Local STT Worker       │ │      Local TTS Worker       │
                  │      (faster-whisper)       │ │     (Qwen3-TTS / Kokoro)    │
                  └─────────────────────────────┘ └─────────────────────────────┘
```

### Architectural Separation Objectives:
1. **Zero GUI Freezing:** No machine learning inference, audio processing, or blocking system I/O may run on the Qt UI thread.
2. **Runtime Isolation:** Heavy C++ runtimes (CTranslate2, ONNX Runtime, llama.cpp) run in dedicated worker processes to prevent memory leaks or DLL conflicts from crashing the desktop interface.
3. **Independent Lifecycle:** Individual workers can be restarted or updated without terminating the user's active session.

---

## 4. Technology Classification Matrix

| Classification | Technologies | Rules & Constraints |
| :--- | :--- | :--- |
| **LOCKED TECHNOLOGY** | • Python 3.12.x<br>• `uv` (`pyproject.toml`, `uv.lock`)<br>• PySide6 + Qt Quick / QML<br>• `sounddevice` (WASAPI)<br>• `pywebrtc-audio`<br>• Silero VAD (ONNX Runtime CPU)<br>• `faster-whisper` (CTranslate2)<br>• `llama.cpp` (`llama-server`)<br>• Qwen3-TTS architecture<br>• Pydantic v2<br>• `pywinauto` (UIA backend)<br>• `pywin32`<br>• Playwright (Async API)<br>• `mss`<br>• SQLite + SQLAlchemy 2.x + Alembic<br>• `keyring` (Windows Credential Manager)<br>• `pytest` + `pytest-qt`<br>• PyInstaller + Inno Setup | **Non-negotiable baseline.** May NOT be changed, swapped, or substituted without explicit user approval. |
| **BENCHMARK-LOCKED** | • Exact Whisper / STT model checkpoint<br>• Exact Local LLM checkpoint & quantization format<br>• LLM context window & GPU offload parameters<br>• Exact Qwen3-TTS model weights & voice profile<br>• Default Cloud AI reasoning provider<br>• STT / VAD latency & sensitivity thresholds | The surrounding engine/wrapper is fixed, but exact checkpoints and configurations must be selected via empirical benchmarking against target hardware. |
| **FUTURE / OPTIONAL** | • Kokoro ONNX (low-resource fallback TTS)<br>• Additional Cloud AI Provider Adapters<br>• Third-Party Tool Plugins (Spotify, GitHub, Gmail SDKs)<br>• Windows Installer script configuration | Optional or deferred capabilities. Do not introduce speculative dependencies until required by an active task. |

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
