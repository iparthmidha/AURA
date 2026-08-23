# AURA

AURA is a planned native Windows 11 voice-first AI assistant designed to provide conversational intelligence, controlled computer interaction, local-first processing, and safe multi-step automation.

It is inspired by the interaction philosophy of assistants such as JARVIS, but is intended to be a real practical Windows desktop application rather than a fictional recreation.

---

## Project Status

* **Current Phase:** Implementation — Stage 7 Complete (Screen Understanding + Structured Local Memory + Reminders + Persistent Settings)
* **Completed Infrastructure & Functional Stages:**
  * **Stage 1 (Bootstrap):** Python 3.12, `uv` environment, `pyproject.toml`, `uv.lock`, src-layout package (`src/aura/`), and unit testing framework (`pytest`).
  * **Stage 2 (App Shell & Voice Foundation):** Native PySide6 + Qt Quick / QML desktop window shell, 6-state authoritative state engine, non-blocking `sounddevice` WASAPI audio capture worker, WebRTC audio processing, and Silero VAD speech segmentation with verified $\ge 500$ ms pre-roll.
  * **Stage 3 (Primary Speech Transcription):** Primary Gemini cloud speech transcription (`gemini-3.7-flash`) via `google-genai` SDK, secure Windows Credential Manager storage via `keyring`, in-memory 16kHz PCM16 WAV encoding (zero disk persistence), and developer configuration/test CLI tools.
  * **Stage 4 (Gemini Live Voice + Conversational Brain):** Real-time persistent Gemini Live bidirectional voice session (`gemini-3.1-flash-live-preview`), streaming 16kHz PCM input, streaming 24kHz PCM output playback via `SpeakerPlayer`, input & output live transcription, masculine professional persona with strict computer-tool guards, WebRTC AEC far-end reference feeding, local & server barge-in / interruption handling, and developer smoke test CLI.
  * **Stage 5 (Safe Structured Tool & Function-Calling Framework):** Typed tool base class with Pydantic validation, RiskPolicy evaluation, physical on-screen confirmation engine, post-execution verification, persistent action audit logging, and full Gemini Live bidirectional tool execution coordination.
  * **Stage 6 (Windows + Files + Browser Execution):** Deterministic Windows computer control (`open_application`, `close_application`, `list_open_windows`, `get_active_window`, `type_text`, `press_key`, `get_system_volume`, `set_system_volume`, `mute_system_volume`, `find_files`, `get_file_info`, `create_folder`, `rename_file`, `move_file`, `open_browser_url`).
  * **Stage 7 (Screen Understanding, Structured Memory, Reminders, Settings):**
    * **Task-Scoped Screen Understanding:** `describe_screen`, `inspect_active_window` with in-memory JPEG bytes, sensitive window privacy blocking, and Gemini Vision analysis.
    * **Structured Local Long-Term Memory:** SQLite + SQLAlchemy + Alembic backed semantic memory (`remember`, `recall_memories`, `list_memories`, `forget_memory`, `update_memory`, `clear_all_memories` with physical confirmation gate and secret rejection).
    * **One-Time Local Reminders, Timers & Alarms:** Deterministic thread scheduler loop with timezone-aware datetime validation, fire-once guarantee, and startup overdue recovery (`create_reminder`, `create_timer`, `create_alarm`, `list_pending_reminders`, `cancel_reminder`).
    * **Persistent Settings:** SQLite-backed user configuration service with master privacy toggles (`screen_understanding_enabled`, `memory_enabled`, `reminder_sound_enabled`, `notification_preview_enabled`).
    * **Desktop UI Overlays:** Restrained QML overlays/drawers for Memory Management and Settings, active reminder banner toasts, and screen capture transparency indicators.
* **Currently Implemented AURA Runtime Capabilities:**
  * Native desktop window UI shell with reactive status and state transitions (`INACTIVE`, `LISTENING`, `PROCESSING`, `EXECUTING`, `SPEAKING`, `ERROR`).
  * Real-time microphone capture with Silero VAD and WebRTC AEC3 preprocessing.
  * Bidirectional real-time voice streaming with Gemini Live (`gemini-3.1-flash-live-preview`).
  * Native speaker playback with instant barge-in flushing on interruption.
  * Deterministic OS automation across applications, files, system volume, and browser.
  * Ephemeral task-scoped screen understanding with sensitive screen protection.
  * Structured semantic long-term memory with secret detection and deduplication.
  * One-time timezone-aware reminders, alarms, and countdown timers.
  * Persistent user settings and action audit sink.
* **Upcoming Implementation Stages:**
  * **Stage 8:** Integration, Packaging & Release (MSIX/InnoSetup installer, system tray lifecycle, Windows startup registration, auto-updater).

---

## Product Vision

AURA is planned to eventually:
* Operate as a native Windows 11 desktop assistant.
* Use voice as the sole conversational and prompt input mechanism.
* Support an explicit ACTIVE / INACTIVE master state for complete privacy control.
* Understand English, Hinglish, colloquialisms, and casual speech.
* Provide concise, professional, calm spoken responses.
* Perform controlled Windows actions across applications, files, and system settings.
* Use deterministic, registered tools for direct operating system actions.
* Support a hybrid intelligence strategy combining local and cloud AI models.
* Maintain utility offline for local system tasks and reasoning.
* Execute multi-step tasks across safe intermediate steps.
* Maintain structured semantic long-term memory locally.
* Support temporary, task-scoped screen awareness on demand.
* Require physical on-screen user confirmation for risky, destructive, or financial actions.
* Maintain a persistent local action audit log.
* Provide an immediate Emergency STOP mechanism via voice and global keyboard shortcut.

---

## Core Principles

### Voice First
Voice is the exclusive input method for conversational queries and commands. There is no standard text-chat canvas.

### Local First
Local execution is preferred whenever technically feasible to ensure low latency, privacy, and offline resilience.

### Privacy by State
When INACTIVE, microphone access is completely severed, with zero voice capture, zero wake-word listening, and zero passive monitoring.

### Tool First
Operating system actions are executed via constrained, registered, and validated tools rather than granting arbitrary system access to AI models.

### Permission Aware
Permissions to access data, process data, transmit data externally, and perform actions are strictly separated.

### Safe Automation
Risky, destructive, financial, or irreversible actions require mandatory physical on-screen user confirmation. Spoken confirmation alone is not permitted for sensitive actions.

### Honest Execution
AURA verifies the outcome of actions whenever possible and reports failures or uncertainties honestly without fabricating success.

### Extensible
The architecture is designed so that AI providers, local models, voice engines, system tools, and third-party integrations remain modular and replaceable.

---

## Planned Interaction Model

The following diagram illustrates the conceptual processing pipeline for user requests. This represents the planned design and is not an implemented architecture:

```
 User Voice Input
        ↓
 Speech Understanding (STT)
        ↓
 Intent Routing & Reasoning
        ↓
 Tool Execution or AI Synthesis
        ↓
 Action Execution / Answer Generation
        ↓
 Post-Action Verification
        ↓
 Spoken Voice Response (TTS)
```

---

## Safety & Privacy

* **Hardware Isolation:** Microphone access is completely closed while INACTIVE.
* **No Audio Persistence:** Raw voice audio streams are never saved to disk.
* **No Transcript Persistence:** Verbatim conversation transcript logs are never stored persistently.
* **Local Structured Memory:** Long-term memory stores only extracted semantic facts and user preferences locally.
* **Secret Exclusion:** Passwords, OTPs, authentication tokens, payment details, and private keys are strictly excluded from memory storage.
* **Cloud Data Boundaries:** Sensitive local files, screenshots, and clipboard data are not sent to cloud AI providers without explicit user consent.
* **Mandatory On-Screen Confirmation:** Dangerous actions (file deletion, system shutdown, shell execution, purchases) mandate a physical on-screen button click.
* **Emergency Stop:** Immediate cancellation of all automation and release of hardware controls upon trigger.
* **Workstation Lock Barrier:** Sensitive actions, screen captures, and confirmation prompts are blocked while Windows is locked.

---

## Project Documentation

The project is governed by six core specification documents:

* **[PRD.md](file:///c:/projects/AURA/PRD.md):** The product source of truth defining behavior, scope, permissions, safety model, and acceptance criteria.
* **[DESIGN.md](file:///c:/projects/AURA/DESIGN.md):** The visual design-language source of truth. It defines color tokens, typography, spacing, and interaction styling derived from Apple design analysis, adapted specifically for a native Windows desktop assistant (not an ecommerce website clone).
* **[TECH_STACK.md](file:///c:/projects/AURA/TECH_STACK.md):** The approved technology source of truth defining locked programming runtimes, desktop frameworks, ML engines, and automation libraries.
* **[AGENTS.md](file:///c:/projects/AURA/AGENTS.md):** The permanent engineering rulebook governing how AI coding agents must plan, inspect, implement, test, and report changes.
* **[ARCHITECTURE.md](file:///c:/projects/AURA/ARCHITECTURE.md):** The approved technical architecture specification defining component boundaries, state machines, worker topologies, and IPC contracts.
* **[README.md](file:///c:/projects/AURA/README.md):** The human-facing project overview and setup documentation.

---

## Development Philosophy

AURA will be constructed strictly through incremental development.

Every major capability must:
1. Have a clearly defined, atomic scope.
2. Be implemented independently with minimal necessary changes.
3. Include focused unit, integration, or synthetic testing.
4. Pass verification before dependent features are introduced.
5. Preserve existing working functionality without regressions.

AI-assisted coding is permitted, provided all generated code is:
* Understandable and clearly structured.
* Testable and verified with evidence.
* Explainable and maintainable by human developers.
* Free from unnecessary abstractions and speculative bloat.

---

## Target Platform

* **Operating System:** Windows 11 (64-bit / x64)
* **Environment:** Native Windows desktop application
* **Approved Technology Baseline:** Defined in [TECH_STACK.md](file:///c:/projects/AURA/TECH_STACK.md) (Python 3.12, `uv`, PySide6 / QML, `sounddevice`, `pywebrtc-audio`, Silero VAD, Google GenAI SDK `google-genai` / `gemini-3.7-flash`, Pydantic v2, `pywinauto`, `pywin32`, Playwright, `mss`, SQLite / SQLAlchemy / Alembic, `keyring`). Optional offline fallback: `faster-whisper`, `llama.cpp`.

---

## Planned Capability Areas

All capability areas listed below represent planned roadmap items and are not currently implemented:

* Voice capture and streaming audio processing
* Local speech-to-text recognition
* Intent classification and hybrid AI model routing
* Local and cloud LLM inference integration
* Windows application lifecycle and focus management
* Local filesystem operations (find, open, move, copy, delete)
* Controlled keyboard and mouse automation
* Browser navigation and DOM interaction
* On-demand screen capture and visual analysis
* Registered deterministic tool execution framework
* Local structured memory store
* Local text-to-speech synthesis
* Timers, alarms, and one-shot reminders
* Background task management and notifications
* Persistent local action audit logging
* Visual safety confirmation dialogs
* Desktop settings and memory editor interface
* Self-contained Windows installer and executable packaging

---

## V1 Capabilities

* **Voice-First Interaction:** Exclusive voice prompt and conversation via streaming Gemini Live (`gemini-3.1-flash-live-preview`).
* **Authoritative Privacy:** Strict ACTIVE / INACTIVE master state; zero mic capture, zero buffering when INACTIVE.
* **Deterministic Windows Control:** Launch and focus apps, literal SendInput typing (Unicode, Hindi, Hinglish), volume control, and window inspection.
* **Safe Filesystem & Browser Tools:** Sandboxed file discovery, revealing in Explorer, and browser navigation.
* **Structured Semantic Memory:** Local SQLite long-term fact memory with secret filtering and user confirmation for clearing.
* **One-Time Reminders & Timers:** Fire-once local countdown timers, alarms, and reminders.
* **Security & Permission Gate:** Visual on-screen confirmation for sensitive actions; Emergency STOP; single-instance protection.

---

## Explicit V1 Exclusions

The following capabilities are strictly out of scope for V1:
* Screen understanding / screenshot capture / vision analysis
* Arbitrary shell / cmd.exe / PowerShell execution
* Destructive file or folder deletion
* Recurring scheduled automation (cron-style tasks)
* Autonomous background agents
* Mobile companion applications (iOS / Android)
* Smart-home and IoT device automation

---

## Development & Build Commands

### Running in Development
```powershell
# Launch Native UI from source
& "C:\projects\AURA\.venv\Scripts\python.exe" -m aura.app.main

# Configure Gemini API Key (stored securely in Windows Credential Manager)
& "C:\projects\AURA\.venv\Scripts\python.exe" -m aura.stt.configure

# Execute Unit & Integration Test Suite (201 tests)
& "C:\projects\AURA\.venv\Scripts\python.exe" -m pytest -v
```

### Production Release Build
```powershell
# Run Preflights & Build Standalone Windows Distribution (dist/AURA/AURA.exe)
& "C:\projects\AURA\.venv\Scripts\python.exe" -m aura.build.release
# or
uv run aura-build
```

### Release Artifacts & Paths
* **Standalone Executable:** `dist/AURA/AURA.exe`
* **Inno Setup Installer Script:** `installer.iss` (Compiles with Inno Setup `ISCC.exe` to `release/AURA_Setup_v0.1.0.exe`)
* **Per-User Database:** `%LOCALAPPDATA%\AURA\data\aura.db`
* **Per-User Technical Logs:** `%LOCALAPPDATA%\AURA\logs\aura.log`
* **Per-User State:** `%LOCALAPPDATA%\AURA\state\`

---

## License

Proprietary / All rights reserved.