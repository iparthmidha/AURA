<div align="center">

```text
 █████╗ ██╗   ██╗██████╗  █████╗
██╔══██╗██║   ██║██╔══██╗██╔══██╗
███████║██║   ██║██████╔╝███████║
██╔══██║██║   ██║██╔══██╗██╔══██║
██║  ██║╚██████╔╝██║  ██║██║  ██║
╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝
```

### 🎙️ Adaptive Unified Responsive Assistant

**A voice-first AI desktop assistant that can understand, act, verify, and stay under your control.**

<p>
  <img src="https://img.shields.io/badge/Platform-Windows_11-0078D4?style=for-the-badge&logo=windows11&logoColor=white" />
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Gemini-Live_AI-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" />
  <img src="https://img.shields.io/badge/PySide6-Native_UI-41CD52?style=for-the-badge&logo=qt&logoColor=white" />
</p>

<p>
  <img src="https://img.shields.io/badge/Voice-English%20%7C%20Hindi%20%7C%20Hinglish-black?style=flat-square" />
  <img src="https://img.shields.io/badge/Safety-Permission_Gated-success?style=flat-square" />
  <img src="https://img.shields.io/badge/Status-AURA_V1_Live-brightgreen?style=flat-square" />
  <img src="https://img.shields.io/badge/Build-Portable_EXE-blueviolet?style=flat-square" />
</p>

<br/>

> **Talk naturally. Let AURA handle the machine.**

</div>

---

## ⚡ What is AURA?

**AURA** is a native Windows AI assistant built to go beyond answering questions.

It listens to natural voice commands, holds real-time conversations, understands English/Hindi/Hinglish, invokes strictly registered local tools, performs desktop actions, verifies important outcomes, and speaks back — all through a safety-first execution layer.

```diff
+ Real-time voice conversation
+ Natural English, Hindi & Hinglish interaction
+ Native Windows application control
+ Safe keyboard and window automation
+ Sandboxed file operations
+ Semantic browser automation
+ System volume control
+ Physical confirmation for risky actions
+ Emergency STOP
+ Barge-in / interrupt while AURA is speaking
+ Verified execution instead of fake "Done" responses
+ Portable Windows build
```

AURA is being built around one simple idea:

> **AI may decide what should happen. Local deterministic code decides whether it is allowed to happen.**

---

## ✨ Why AURA?

Most assistants can answer:

> *"How do I open Chrome?"*

AURA is designed to actually:

> *"Open Chrome."*

…and then execute the action through a validated local tool, verify the result, and report what actually happened.

That distinction powers the entire project.

| Traditional Chat Assistant | AURA |
|---|---|
| Gives instructions | Executes supported actions |
| Mostly text-first | Voice-first |
| Generic tool calls | Typed + validated local tools |
| May assume success | Verifies important outcomes |
| One language style | English + Hindi + Hinglish |
| Hidden permission logic | Deterministic local safety policy |
| Voice confirmation can be risky | Sensitive actions require physical confirmation |

---

## 🎙️ Real-Time Voice Core

AURA uses a persistent **Gemini Live** session for low-latency, bidirectional voice interaction.

```mermaid
flowchart LR
    U["🎙️ You"] --> MIC["Microphone"]
    MIC --> WEBRTC["WebRTC\nAEC • NS • AGC"]
    WEBRTC --> VAD["Silero VAD"]
    VAD --> LIVE["Gemini Live"]
    LIVE --> BRAIN["Intent / Conversation"]
    BRAIN --> TOOLS["AURA Tool Layer"]
    TOOLS --> OS["Windows / Files / Browser"]
    LIVE --> AUDIO["24 kHz Audio"]
    AUDIO --> SPK["🔊 Speaker"]
    SPK -. "AEC reference" .-> WEBRTC
```

### Voice behavior

- Persistent conversation while **ACTIVE**
- English, Hindi and Hinglish
- Real-time input/output transcription
- Natural multi-turn context
- Local + server-side barge-in
- Speaker output is fed back into echo cancellation
- Temporary audio gaps do not terminate a speaking turn
- `turn_complete` does not kill the Live session

---

## 🧠 AURA State Engine

AURA exposes a small, deterministic public state machine:

```text
INACTIVE
   │
   ▼
LISTENING ──────► PROCESSING ──────► EXECUTING
   ▲                                      │
   │                                      ▼
   └────────────── SPEAKING ◄─────────────┘
                      │
                      ▼
                    ERROR
```

### Privacy invariant

> **INACTIVE means inactive.**

When AURA is inactive, microphone access is stopped and no background voice listening continues.

On Windows lock/sleep, the microphone is stopped and AURA returns to an inactive-safe state.

---

## 🛠️ What Can AURA Do?

### 🪟 Windows Control

- Open supported applications
- Focus running applications
- Gracefully close applications
- List open windows
- Read the active window metadata
- Type literal text into supported focused apps
- Press allowlisted navigation keys

Examples:

```text
"AURA, open Chrome."
"Notepad kholo."
"Type: Meeting moved to 4 PM."
"Which window is active?"
```

---

### 📁 Files & Folders

AURA operates inside approved user locations such as **Desktop, Downloads and Documents**.

- Find files by metadata
- Get file information
- Open files
- Reveal files in File Explorer
- Create folders
- Rename files/folders
- Move files/folders

```text
"Downloads mein latest PDF dhundo."
"Open that file."
"Create a folder called Assignments."
"Move this file to Documents."
```

> File operations are sandboxed. Path traversal, sensitive system locations and arbitrary model-generated paths are rejected.

---

### 🌐 Browser Automation

AURA uses **Playwright** for semantic browser interaction.

- Open browser pages
- Navigate to URLs
- Search the web
- Read basic page information
- Click semantic elements
- Type into supported fields
- Press Enter

Instead of trusting random screen coordinates, AURA prefers:

```text
role → accessible name → label → semantic text
```

This keeps browser automation more predictable and auditable.

---

### 🔊 System Audio

- Read current master volume
- Set volume from `0–100`
- Mute/unmute system audio
- Verify the resulting value

```text
"Volume 30 percent kar do."
"Mute kar."
"Current volume kya hai?"
```

---

### 🧮 Utility Tools

- AURA runtime/status query
- Safe calculations
- Structured tool results

```text
"What is your current status?"
"Calculate 144 divided by 12."
```

---

## 🛡️ Safety Is Part of the Architecture

AURA does **not** give the language model unrestricted access to your computer.

Every real action flows through a local safety boundary:

```mermaid
flowchart LR
    G["Gemini\nIntent"] --> R["Typed Tool Registry"]
    R --> V["Pydantic Validation"]
    V --> P["Permission Engine"]
    P -->|Safe| E["Execute"]
    P -->|Risky| C["Physical Confirmation"]
    C --> E
    P -->|Blocked| X["Reject"]
    E --> Z["Verify"]
    Z --> A["Audit Result"]
    A --> S["AURA Speaks Outcome"]
```

### Core protections

```diff
+ Strongly typed Pydantic tool arguments
+ Local permission engine
+ Physical on-screen confirmation
+ Execution verification
+ Emergency STOP
+ Structured audit events
+ App allowlisting
+ Sandboxed filesystem access
+ Safe browser schemes
+ No model-supplied executable paths
+ No arbitrary shell execution
+ No eval / exec
+ No random coordinate clicking
+ No automatic password / OTP / card handling
```

### Physical confirmation

For confirmation-gated actions, saying:

```text
"yes"
"haan"
"do it"
```

is **not** sufficient.

The user must physically approve the pending action in AURA's desktop UI.

---

## 🚨 Emergency STOP

AURA includes an Emergency STOP path designed to cancel active work immediately.

It can cancel:

- active tool execution
- queued speaker output
- pending confirmation
- stale tool results

The goal is simple:

> **The user always has the final word.**

---

## 🏗️ Architecture

```text
AURA
│
├── 🎙️ INPUT
│   ├── sounddevice / WASAPI
│   ├── WebRTC AEC + NS + AGC
│   └── Silero VAD
│
├── 🧠 INTELLIGENCE
│   └── Gemini Live
│
├── 🔧 TOOL SYSTEM
│   ├── ToolRegistry
│   ├── Pydantic validation
│   ├── ToolCoordinator
│   └── Verification
│
├── 🛡️ SAFETY
│   ├── PermissionEngine
│   ├── ConfirmationEngine
│   ├── Emergency STOP
│   └── Audit events
│
├── 🪟 WINDOWS
│   ├── ApplicationManager
│   ├── WindowManager
│   ├── KeyboardManager
│   └── SystemAudioManager
│
├── 📁 FILESYSTEM
│   ├── PathResolver
│   └── FileSystemManager
│
├── 🌐 BROWSER
│   └── Playwright BrowserController
│
└── 🖥️ UI
    └── PySide6 + QML
```

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Language | **Python 3.12** |
| Package / Environment | **uv** |
| Desktop UI | **PySide6 + QML** |
| Conversational AI | **Google Gemini Live** |
| Gemini SDK | **google-genai** |
| Microphone | **sounddevice / WASAPI** |
| Audio Processing | **WebRTC AEC / NS / AGC** |
| Voice Activity Detection | **Silero VAD (ONNX)** |
| Validation | **Pydantic v2** |
| Windows Automation | **pywinauto + pywin32** |
| Browser Automation | **Playwright** |
| System Audio | **pycaw + comtypes** |
| Process Inspection | **psutil** |
| Secret Storage | **Windows Credential Manager via keyring** |
| Testing | **pytest + pytest-qt** |
| Packaging | **PyInstaller** |

---

## 🔐 Privacy Model

AURA deliberately keeps several boundaries strict:

- Raw microphone audio is not intentionally persisted
- Conversation audio/transcripts are treated as ephemeral runtime data
- API keys are never hardcoded into the repository
- Gemini credentials are stored through **Windows Credential Manager**
- File search is metadata-oriented unless an explicit tool needs more
- Passwords, OTPs and card/security credentials are not automatically handled
- Inactive mode shuts down microphone access

---

## 🚀 Getting Started

### Requirements

```text
Windows 11
Python 3.12
uv
Google Gemini API key
Microphone + speakers/headphones
```

### 1. Clone and enter the project

```powershell
git clone <repository-url>
cd AURA
```

### 2. Install dependencies

```powershell
uv sync
```

### 3. Securely configure Gemini

```powershell
uv run aura-configure-gemini
```

The key is stored through Windows Credential Manager — not committed to the repository.

### 4. Start AURA

```powershell
uv run aura
```

AURA starts **INACTIVE** by design. Activate it from the desktop interface when you want microphone access.

---

## 📦 Portable Windows Build

AURA can also be packaged as a native Windows portable build.

```text
dist/
└── AURA/
    ├── AURA.exe
    └── _internal/
```

> **Keep `AURA.exe` and `_internal` together.** The executable is part of the complete portable folder, not a standalone single-file binary.

No global installation is required for the portable build.

---

## 🧪 Testing

Run the complete test suite:

```powershell
uv run pytest -v
```

The project includes coverage for areas such as:

- state transitions
- audio lifecycle
- Gemini Live session handling
- speaker playback
- barge-in
- tool schema validation
- permission policies
- physical confirmations
- tool coordination
- Windows app resolution
- filesystem sandboxing
- browser tools
- system volume
- security invariants

---

## 🎯 Example Session

```text
You   : AURA, activate.

AURA  : Ready.

You   : Open Chrome.
AURA  : Opening Chrome.

You   : Open Notepad and type "Project meeting at 4 PM."
AURA  : Done.

You   : Set volume to 25 percent.
AURA  : Volume set to 25 percent.

You   : Downloads mein latest PDF dhundo.
AURA  : I found the matching file.

You   : Stop.
AURA  : Stopped.
```

---

## 🗺️ Roadmap

### ✅ AURA V1 — Core Desktop Assistant

- [x] Native Windows desktop shell
- [x] Strict ACTIVE / INACTIVE privacy
- [x] Real-time Gemini Live voice
- [x] English / Hindi / Hinglish
- [x] Barge-in / interruption
- [x] Safe typed tool framework
- [x] Physical confirmation system
- [x] Windows app control
- [x] Keyboard input
- [x] Sandboxed file operations
- [x] Semantic browser automation
- [x] Master volume control
- [x] Emergency STOP
- [x] Portable Windows build

### 🔥 AURA V2 — Daily Assistant

Planned next:

- [ ] Fixed consistent AURA voice across sessions
- [ ] Automatic specialist-model routing
- [ ] Chrome as AURA's default browser
- [ ] Personal / Infinity / College Chrome profile awareness
- [ ] Reuse relevant existing browser tabs
- [ ] Visible computer-use workflows
- [ ] **"ChatGPT se karwa"** → open ChatGPT visibly, type the prompt, send and retrieve result
- [ ] Visible Gmail drafting
- [ ] ChatGPT → Gmail cross-app workflows
- [ ] Bounded multi-step task orchestration
- [ ] Better daily productivity workflows

> V2 is intentionally planned around **visible computer use**: when AURA works on a website, the user should be able to watch the action happen on screen.

---

## 🚫 Intentionally Not Allowed

AURA currently avoids capabilities that would weaken the safety model:

```diff
- Arbitrary CMD / PowerShell execution from the AI
- Model-supplied executable paths
- Arbitrary filesystem access
- Silent destructive actions
- Random coordinate clicking
- Automatic passwords / OTPs / card details
- Invisible final-action approval
- Screen-reading / desktop vision in the current scope
```

---

## 💡 Design Philosophy

AURA is not trying to become an unrestricted autonomous bot.

It is being built as a **controlled personal computer agent**:

```text
Natural Conversation
        ↓
Intent
        ↓
Typed Local Tool
        ↓
Validation
        ↓
Permission / Confirmation
        ↓
Execution
        ↓
Verification
        ↓
Truthful Response
```

**Model intelligence + deterministic execution + user control.**

That is AURA.

---

## 👨‍💻 Built By

<div align="center">

### **Parth Midha**

B.Sc. (Hons.) Computer Science  
Sri Guru Gobind Singh College of Commerce, University of Delhi

<br/>

**AURA is a personal project built to explore real-time conversational AI, safe desktop automation and practical human-computer interaction.**

<br/>

### `VOICE → INTENT → ACTION → VERIFY`

<br/>

⭐ **If AURA looks interesting, consider starring the repository.**

</div>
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
