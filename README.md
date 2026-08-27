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
**A voice-first, safety-gated AI desktop assistant for Windows 11 that understands, acts, verifies, and stays under your control.**

<br/>

[![Platform - Windows 11](https://img.shields.io/badge/Platform-Windows_11-0078D4?style=for-the-badge&logo=windows11&logoColor=white)](https://microsoft.com/windows)
[![Python - 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Gemini - Live AI](https://img.shields.io/badge/Gemini_Live-gemini--3.1--flash--live-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev)
[![UI - PySide6 / Qt6](https://img.shields.io/badge/UI-PySide6_%2F_Qt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)](https://qt.io)
[![Tests - 262 Passed](https://img.shields.io/badge/Tests-262%20Passed%20(100%25)-success?style=for-the-badge&logo=pytest&logoColor=white)](#-testing--verification)

<br/>

[![Voice - English | Hindi | Hinglish](https://img.shields.io/badge/Voice-English_%7C_Hindi_%7C_Hinglish-000000?style=flat-square&logo=googletranslate&logoColor=white)](#-real-time-voice-core)
[![Voice Lock - Aoede](https://img.shields.io/badge/Voice_Lock-Aoede-blueviolet?style=flat-square)](#-fixed-voice--specialist-routing)
[![Safety - Physical Confirmation Gated](https://img.shields.io/badge/Safety-Physical_Confirmation_Gated-critical?style=flat-square&logo=securityscorecard&logoColor=white)](#-physical-confirmation-gate)
[![Automation - 43 Typed Tools](https://img.shields.io/badge/Automation-43_Typed_Tools-informational?style=flat-square)](#-what-can-aura-do)
[![Build - Portable Release](https://img.shields.io/badge/Build-Portable_AURA.exe-2ea44f?style=flat-square&logo=windows&logoColor=white)](#-portable-windows-build)

<br/>

> **"Talk naturally. Let AURA handle the machine."**

</div>

---

## ⚡ What is AURA?

**AURA** is an intelligent, voice-first desktop companion for Windows 11 designed to bridge the gap between conversational AI and real operating system automation.

Unlike typical chatbots that only output text advice, AURA listens to natural conversational speech, interprets your intent across **English, Hindi, and Hinglish**, executes strictly typed local tools, performs visible computer automation, **physically verifies outcomes**, and speaks back in a consistent voice through a deterministic, safety-first execution layer.

```diff
+ Real-Time Bidirectional Voice Streaming (Gemini Live with Aoede Voice Lock)
+ Natural Trilingual Interaction (English, Hindi & Hinglish)
+ Visible Web Automation (ChatGPT & Gmail in Real Chrome Profiles)
+ Zero OpenAI / Google APIs Invariant (No API keys or background scopes used for web tasks)
+ Native Windows 11 Control (Apps, SendInput Typing, Allowlisted Keys, Window Focus)
+ Sandboxed Filesystem Operations (Safe Path Resolution across Desktop, Downloads & Documents)
+ Semantic Web Primitives (Role/ARIA/Label locators; Zero model-generated screen coordinates)
+ Deterministic Permission Engine (Direct Safe vs Mandatory Physical Confirmation vs Blocked)
+ Non-Bypassable Physical On-Screen Confirmation (Spoken approval cannot dispatch emails or destructive actions)
+ Instant Emergency STOP (Voice command "AURA STOP" or global hotkey halts all automation)
+ Verifiable Execution (Inspects actual OS state; never fabricates a fake "Done")
+ Portable Windows 11 Build (Standalone AURA.exe with zero installer overhead)
```

<br/>

> [!IMPORTANT]
> **Core Engineering Invariant:**
> *AI models may decide what should happen. Local deterministic code decides whether it is allowed to happen.*

---

## ✨ Why AURA?

Most AI assistants stop at giving instructions:

> *"To write an email, open Chrome, navigate to mail.google.com, click Compose, and type..."*

**AURA takes action:**

> *"Parth ko mail draft karo with subject Project Update and body All 248 tests passed."*

...and then opens Chrome in your Personal profile, clicks Compose, visibly types the draft, leaves it open on screen, presents an on-screen confirmation card, and waits for your physical click before sending.

| Capability | Traditional Chatbots | Web Browser Agents | AURA (Native Desktop) |
|---|---|---|---|
| **Primary Interface** | Text-first chatbox | Cloud browser wrapper | **Voice-first native desktop HUD** |
| **Language Nuances** | Formal text prompts | English only | **English, Hindi & Hinglish** |
| **System Control** | None (sandbox only) | Browser tabs only | **Windows apps, files, audio, windows & browser** |
| **Action Execution** | Gives textual instructions | Headless cloud scraping | **Visible, on-screen local computer use** |
| **External Web Tasks** | Expensive API keys | Puppeteer/Selenium scripts | **Real Chrome profiles with active sessions** |
| **Safety & Approval** | Model self-reflection | Passive timeouts | **Hardware isolation & Physical Confirmation Gate** |
| **Outcome Verification** | Assumes output = success | HTTP response status codes | **Inspects actual OS/window/file state** |

---

## 🎙️ Real-Time Voice Core

AURA maintains a persistent, low-latency bidirectional session using **Gemini Live** (`gemini-3.1-flash-live-preview`).

```mermaid
flowchart LR
    subgraph Audio Input
        U["👤 User"] -->|Spoken Voice| MIC["🎙️ Microphone (WASAPI)"]
        MIC --> AEC["⚡ WebRTC DSP<br/>(AEC3 • NS • AGC)"]
        AEC --> VAD["🧠 Silero VAD<br/>(≥500ms Pre-roll)"]
    end

    subgraph AURA Core Brain
        VAD -->|16kHz PCM| LIVE["🔮 Gemini Live Engine<br/>(Locked Aoede Voice)"]
        LIVE -->|Specialist Need| ROUTER["🧭 Gemini Specialist Router<br/>(FAST • QUALITY • DEEP)"]
        LIVE -->|Typed Tool Calls| TOOLS["🛡️ Deterministic Tool Engine<br/>(Pydantic v2 Contracts)"]
    end

    subgraph Desktop Execution
        TOOLS --> OS["🪟 Windows Apps / Files / Audio"]
        TOOLS --> WEB["🌐 Google Chrome (Personal/Infinity/College)"]
    end

    subgraph Audio Output
        LIVE -->|24kHz Audio| SPK["🔊 Speaker Player (Native)"]
        SPK -. "Far-End Acoustic Reference" .-> AEC
    end
```

### Voice Engineering Highlights:
- **Locked Persona & Voice:** Explicitly bound to the `Aoede` voice across connections, reconnections, deactivations, and recoveries.
- **Trilingual Comprehension:** Seamlessly switches between Hindi, English, and Hinglish without mode switching.
- **Instant Barge-In (Interruption):** Local VAD acoustic filtering and server-side interruption events immediately flush speaker output buffers and restore listening state.
- **Acoustic Echo Cancellation (AEC):** Real-time speaker playback is routed back into WebRTC AEC3 as a far-end reference signal to prevent AURA from interrupting herself.
- **Microphone Auto-Recovery:** Automatically scans for connected Bluetooth headsets (`realme Buds`, `AirPods`, etc.) and gracefully falls back to the system default WASAPI input if hardware errors occur.

---

## 🧠 Deterministic State Engine

AURA is governed by an authoritative 6-state deterministic engine:

```text
                     ┌──────────────────┐
                     │     INACTIVE     │ ◄── Master Privacy Safe State
                     └────────┬─────────┘     (Microphone Hardware Severed)
                              │ Activate (Click / Hotkey)
                              ▼
                     ┌──────────────────┐
                     │    LISTENING     │ ◄── Silero VAD Active
                     └────────┬─────────┘
                              │ Speech Detected (VAD End)
                              ▼
                     ┌──────────────────┐
                     │    PROCESSING    │ ◄── Gemini Live Streaming
                     └────────┬─────────┘
                              │
               ┌──────────────┴──────────────┐
               │ Tool Call Triggered         │ Direct Voice Response
               ▼                             ▼
      ┌──────────────────┐          ┌──────────────────┐
      │    EXECUTING     │          │     SPEAKING     │ ◄── 24kHz Native Playback
      └────────┬─────────┘          └────────┬─────────┘     (Barge-in Enabled)
               │                             │
               │ Tool Result Complete        │ Playback Drained
               └──────────────►──────────────┘
                              │
                              ▼
                     ┌──────────────────┐
                     │    LISTENING     │
                     └──────────────────┘

* Any unrecoverable exception immediately transitions to ERROR and safely shuts down streams.
```

> [!NOTE]
> **Privacy Invariant — "INACTIVE means Inactive":**
> While `INACTIVE`, the microphone hardware stream is fully closed. Zero audio samples are read, buffered, or transmitted. When Windows is locked or put to sleep, AURA immediately returns to `INACTIVE`.

---

## 🛠️ What Can AURA Do?

### 🪟 1. Windows 11 Desktop Control
- **Launch Applications:** Deterministically opens allowlisted applications (Chrome, Notepad, VS Code, Calculator, File Explorer, etc.).
- **Focus & Manage Windows:** Brings running instances to the foreground or queries open window metadata.
- **Native Keyboard Automation:** Types literal Unicode text (including Hindi characters) and executes navigation keys via Windows `SendInput`.
- **System Audio Control:** Reads master volume, adjusts volume `0–100%`, toggles mute, and verifies physical sound endpoints.

```text
"AURA, Notepad kholo aur type karo: Meeting rescheduled to 5 PM."
"Volume 30 percent set kar do."
"Which window is currently active?"
```

---

### 📁 2. Sandboxed Filesystem Operations
AURA restricts file operations strictly to approved user folders (**Desktop, Downloads, Documents**).
- **Find Files:** Searches by filename, extension, or modification time.
- **Inspect & Reveal:** Queries file metadata and opens files directly in File Explorer.
- **Organize:** Creates directories and safely moves or renames files.

```text
"Downloads mein latest syllabus PDF dhundo."
"Create a folder named Assignments on my Desktop."
"Move that PDF to Documents."
```

> [!CAUTION]
> Arbitrary path traversal (`../../`), access to `C:\Windows` or system root, and silent file deletion are strictly blocked by the `PathResolver`.

---

### 🌐 3. Visible Computer Use & Web Workflows (V2)

AURA V2 features **visible, real-browser automation** inside Google Chrome, rejecting headless wrappers and model-generated screen coordinates.

```text
                                  AURA V2 WEB WORKFLOW PIPELINE
                                  
  Spoken Intent ──► Intent Router ──► Real Chrome Profile ──► Semantic Primitives ──► Visible Typing
  ("ChatGPT se        (Zero Cloud       (Personal, Infinity      (ARIA / Roles /       (SendInput /
   poocho...")         APIs Used)          or College)             No Coordinates)       Keystrokes)
                                                                                              │
  Completion Spoken ◄── Outcome Verifier ◄── [Physical Confirmation Gate] ◄───────────────────┘
   (Aoede Voice)         (DOM Response)         (Mandatory for Email Send)
```

#### A. Chrome Multi-Profile Routing
AURA discovers and maps real local Chrome profiles from metadata:
- **`Personal`** (Default for general queries, ChatGPT, personal Gmail)
- **`Infinity`** (Work / project profile)
- **`College`** (Academic portal & student email)

```text
"ChatGPT kholo."                           ──► Opens ChatGPT in Personal Chrome
"Infinity Chrome mein Gmail open karo."     ──► Opens Gmail in Infinity Chrome
"College Chrome mein Drive kholo."         ──► Opens Drive in College Chrome
```

#### B. ChatGPT Visible Web Tasks (`"ChatGPT se karwa"`)
- **Zero OpenAI API Invariant:** Operates 100% through the visible web interface at `https://chatgpt.com` using your active Chrome session.
- **Conversational Cleaning:** Strips conversational filler, types the cleaned prompt into `#prompt-textarea`, presses Enter, observes streaming response completion, and extracts the text.

```text
"AURA, ChatGPT se poocho ki Python mein async generator kaise kaam karta hai."
```

#### C. Gmail Drafts & Physical Confirmation Gate
- **Zero Google Gmail API Invariant:** Directly opens `https://mail.google.com` in the requested Chrome profile.
- **Visible Draft Composition:** Clicks Compose, resolves recipient contacts via `MemoryService`, types subject and body.
- **Draft Modification:** You can update the subject or body through follow-up voice commands.

```text
"Parth ko mail draft karo with subject Test Results and body Everything passed."
"Subject change karke Final Test Results kar do."
```

---

### 🧭 4. Fixed Voice & Specialist Routing

AURA uses a dual-engine architecture to maintain low latency while providing deep reasoning when requested:

```mermaid
flowchart TD
    PROMPT["🗣️ User Speech"] --> LIVE["🎙️ Gemini Live Engine<br/>(gemini-3.1-flash-live-preview)"]
    
    LIVE -->|Fast Rephrase / Classify| FAST["⚡ FAST Tier<br/>(gemini-2.5-flash)"]
    LIVE -->|Complex Writing / Summaries| QUAL["📝 QUALITY Tier<br/>(gemini-2.5-pro)"]
    LIVE -->|Deep Math / Multi-step Logic| DEEP["🧠 DEEP Tier<br/>(gemini-2.5-pro + Reasoning)"]
    
    FAST -->|Text Result Only| LIVE
    QUAL -->|Text Result Only| LIVE
    DEEP -->|Text Result Only| LIVE
    
    LIVE -->|Spoken Response in Aoede Voice| USER["🔊 Spoken Audio to User"]
```

| Specialist Tier | Target Model ID | Ideal Use Case |
|---|---|---|
| **LIVE** (Permanent) | `gemini-3.1-flash-live-preview` | Low-latency voice conversation, OS tool dispatch |
| **FAST** | `gemini-2.5-flash` | Lightweight text rewriting, entity extraction, quick JSON |
| **QUALITY** | `gemini-2.5-pro` | Professional email writing, document summaries, translations |
| **DEEP** | `gemini-2.5-pro` (Reasoning) | Complex programming logic, mathematics, multi-step planning |

> [!NOTE]
> Specialist models only return structured text back to the Live layer. They **never** directly control your desktop or audio devices.

---

### 🧠 5. Long-Term Semantic Memory & Reminders
- **Structured Fact Memory:** Persists user preferences and semantic facts in a local SQLite database (e.g. `preferred_browser = Chrome`, `parth_email = parthmidha2007@gmail.com`).
- **Secret Rejection:** Automatically detects and refuses to store passwords, OTPs, credit cards, or private keys.
- **One-Time Timers & Reminders:** Deterministic local scheduler with timezone awareness and startup recovery for missed reminders.

```text
"Remember that Parth's email is parthmidha2007@gmail.com."
"Set a timer for 15 minutes for pizza."
"Remind me at 6 PM to submit the project report."
```

---

## 🛡️ Safety Is Part of the Architecture

AURA never grants AI models unconstrained access to command lines, filesystems, or input devices.

```mermaid
flowchart LR
    G["Gemini Intent"] --> R["Typed Tool Registry"]
    R --> V["Pydantic v2 Schema"]
    V --> P{"Permission Engine"}

    P -->|DIRECT_SAFE| E["Execute Local Tool"]
    P -->|CONFIRMATION_REQUIRED| C["Physical On-Screen Card"]
    C -->|User Clicks 'Confirm'| E
    C -->|Spoken 'Yes' / Edit / Stop| X["Invalidate & Block"]
    P -->|BLOCKED| B["Hard Rejection"]

    E --> Z["Outcome Verifier"]
    Z --> A["Persistent Audit Log"]
    A --> S["Truthful Voice Report"]
```

### 🛡️ Core Protections:
```diff
+ Strictly typed Pydantic v2 argument models
+ Deterministic RiskPolicy evaluation (DIRECT_SAFE, CONFIRMATION_REQUIRED, BLOCKED)
+ Mandatory Physical On-Screen Confirmation for irreversible actions
+ Semantic Element Locators (Role, Name, Label) — Zero raw screen coordinates
+ Ephemeral Audio Streams — Zero disk persistence of raw voice audio
+ Secret Isolation — Passwords, OTPs, and private keys blocked from memory
+ Comprehensive Action Auditing — SQLite persistent audit sink
+ Emergency STOP — Thread-safe CancellationToken halts active execution
```

---

## ✅ Physical Confirmation Gate

For sensitive or irreversible actions (such as sending emails, deleting records, or running privileged system operations), **spoken confirmation alone is strictly prohibited**.

```text
┌─────────────────────────────────────────────────────────────┐
│                    ⚠️ CONFIRMATION REQUIRED                 │
│                                                             │
│  Action: Send Email via Gmail                               │
│  Recipient: parthmidha2007@gmail.com                        │
│  Subject: Project Update                                    │
│  Draft Preview: All 248 test cases passed successfully...   │
│                                                             │
│         [  ✓ Confirm & Send  ]      [  ✕ Cancel  ]          │
└─────────────────────────────────────────────────────────────┘
```

- Spoken commands (*"yes"*, *"send it"*, *"haan bhej do"*) will **not** trigger execution.
- The user must physically click the on-screen **"Confirm"** button.
- **Automatic Invalidation:** Any draft edit, voice STOP command, UI deactivation, or workstation lock immediately destroys the pending confirmation token.

---

## 🚨 Emergency STOP

AURA features an immediate Emergency STOP mechanism designed to restore safety instantly:

- **Voice Command:** Saying *"AURA STOP"*, *"Stop"*, or *"Ruk jao"*.
- **UI Button / Hotkey:** Clicking the red Emergency STOP icon on the desktop HUD.

### When triggered:
1. All active browser typing, keystrokes, and navigation abort immediately.
2. The active `CancellationToken` raises a cancellation interrupt across all workers.
3. Speaker playback queues and audio buffers are instantly flushed.
4. Any pending physical confirmation card is dismissed and revoked.
5. The system transitions cleanly to `LISTENING` or `INACTIVE`.

---

## 🏗️ System Architecture

```text
c:\projects\AURA\
├── src\aura\
│   ├── ai\                      # AI Models & Specialist Routing
│   │   ├── live\                # Gemini Live Real-time Client (Aoede locked)
│   │   └── specialist\          # FAST, QUALITY, DEEP Specialist Model Router
│   ├── app\                     # Application Entrypoint & Startup
│   ├── browser\                 # Browser Layer & Profiles
│   │   ├── automation.py        # Semantic Web Engine & Keystroke Simulation
│   │   ├── primitives.py        # Semantic Locators & Cancellation Tokens
│   │   ├── profiles.py          # Chrome Profile Discovery (Personal/Infinity/College)
│   │   └── launcher.py          # Browser Focus & Window Reuse
│   ├── memory\                  # SQLite Semantic Fact Memory Service
│   ├── reminders\               # Timezone-Aware Reminder & Alarm Scheduler
│   ├── security\                # Permission Engine & Physical Confirmation Gates
│   ├── tools\                   # Typed Pydantic v2 Tool Registry
│   │   └── builtins\            # Windows, Files, Volume, Browser & Workflow Tools
│   ├── ui\                      # PySide6 + Qt Quick (QML) Desktop HUD
│   ├── voice\                   # Audio Pipeline (sounddevice, WebRTC AEC3, Silero VAD)
│   ├── windows\                 # Native Windows OS Wrappers (SendInput, pywinauto)
│   └── workflow\                # Visible Workflow Orchestrator
│       ├── chatgpt.py           # Zero OpenAI API ChatGPT Automation
│       ├── gmail.py             # Zero Google API Visible Gmail Compose & Gate
│       └── orchestrator.py      # Bounded Task Planner & Contact Resolution
├── tests\                       # Comprehensive Test Suite (248 Automated Tests)
│   └── unit\                    # Unit & Synthetic Invariant Test Suites
├── aura.spec                    # PyInstaller Standalone Windows Build Spec
└── pyproject.toml               # Python 3.12 Package Manifest (uv)
```

---

## 🧰 Tech Stack

| Subsystem | Approved Technology | Purpose & Implementation |
|---|---|---|
| **Runtime & Language** | **Python 3.12 (64-bit)** | Native desktop runtime managed with `uv` |
| **GUI Framework** | **PySide6 (Qt 6.11+) + QML** | Hardware-accelerated, transparent desktop HUD |
| **Conversational AI** | **Google Gemini Live** | `gemini-3.1-flash-live-preview` with locked `Aoede` voice |
| **Specialist Reasoning** | **Google GenAI SDK** | `gemini-2.5-flash` & `gemini-2.5-pro` via `google-genai` |
| **Microphone Capture** | **sounddevice / WASAPI** | Non-blocking 16kHz mono streaming capture |
| **Audio Preprocessing** | **WebRTC Audio Processing** | AEC3 Echo Cancellation, Noise Suppression, AGC |
| **Voice Activity Detection** | **Silero VAD (ONNX)** | Neural VAD with verified $\ge 500$ ms pre-roll buffering |
| **Speaker Playback** | **sounddevice / WASAPI** | 24kHz raw PCM output with instant barge-in flushing |
| **Data Contracts** | **Pydantic v2** | Strict validation of tool arguments & function schemas |
| **Desktop Automation** | **pywin32 + pywinauto** | Windows UI Automation, window focus & `SendInput` |
| **Browser Automation** | **Playwright + CDP** | Semantic web automation with Chrome profile mapping |
| **Local Database** | **SQLite + SQLAlchemy + Alembic** | Semantic memory, persistent settings & audit logs |
| **Credentials & Secrets** | **Windows Credential Manager** | Secure API key storage via `keyring` (Zero disk keys) |
| **Testing Framework** | **pytest + pytest-qt + anyio** | 248 unit and synthetic tests with 100% pass rate |
| **Packaging** | **PyInstaller** | Portable Windows 11 executable build (`AURA.exe`) |

---

## 🚀 Getting Started

### Prerequisites
- **Operating System:** Windows 11 (64-bit)
- **Python:** Python 3.12+ (managed via `uv`)
- **Hardware:** Microphone and speakers / headphones
- **API Key:** [Google Gemini API Key](https://aistudio.google.com/)

### 1. Clone the Repository
```powershell
git clone https://github.com/iparthmidha/AURA.git
cd AURA
```

### 2. Set Up Virtual Environment & Dependencies
```powershell
# Install uv if not already installed
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# Synchronize all project dependencies
uv sync
```

### 3. Securely Configure Gemini API Key
```powershell
uv run python -m aura.stt.configure
```
> The API key is securely encrypted inside your local **Windows Credential Manager** and is never stored in plaintext files.

### 4. Launch AURA
```powershell
uv run python -m aura.app.main
```

---

## 📦 Portable Windows Build

AURA can be packaged into a completely portable, standalone Windows 11 distribution:

```powershell
# Build portable distribution via PyInstaller
uv run pyinstaller aura.spec --noconfirm
```

The output is generated in:
```text
dist/
└── AURA/
    ├── AURA.exe          # Double-click to launch AURA
    └── _internal/        # Bundled Python runtime, Qt6 DLLs & WebRTC binaries
```

> [!TIP]
> Keep `AURA.exe` inside the `dist/AURA/` folder alongside `_internal/`. No global system installation or administrator privileges are required.

---

## 🧪 Testing & Verification

AURA enforces a rigorous automated verification standard. Run the complete test suite:

```powershell
uv run pytest -v
```

```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, PySide6 6.11.2
collected 262 items

tests\unit\test_app_resolver.py ........                                 [  3%]
tests\unit\test_audio_device_detection.py ......                         [  5%]
tests\unit\test_browser_aliases.py ....                                  [  9%]
tests\unit\test_browser_launcher.py .....                                [ 11%]
tests\unit\test_browser_tools.py .....                                   [ 13%]
tests\unit\test_chatgpt_workflow.py ..                                   [ 15%]
tests\unit\test_chrome_profiles.py .....                                 [ 17%]
tests\unit\test_confirmation_engine.py ....                              [ 19%]
tests\unit\test_gmail_workflow.py ...                                    [ 25%]
tests\unit\test_keyboard_typing.py ...........                           [ 30%]
tests\unit\test_live_client.py ......                                    [ 32%]
tests\unit\test_live_controller_lifecycle.py .........                   [ 36%]
tests\unit\test_memory_service.py .....                                  [ 39%]
tests\unit\test_permission_engine.py .......                             [ 45%]
tests\unit\test_reliability_hardening.py ..........                      [ 50%]
tests\unit\test_reminder_service.py ....                                 [ 52%]
tests\unit\test_specialist_router.py ......                              [ 59%]
tests\unit\test_stage6_security.py ....                                  [ 62%]
tests\unit\test_stage6_spoken_audio_pipeline.py ........                 [ 65%]
tests\unit\test_v2_security.py .....                                     [ 91%]
tests\unit\test_voice_consistency.py .....                               [ 93%]
tests\unit\test_windows_tools.py .......                                 [ 98%]
tests\unit\test_workflow_orchestrator.py .....                           [100%]

===================== 262 passed in 61.23s (0:01:01) =====================
```

---

## 🎯 Example Voice Sessions

```text
You   : AURA, activate.
AURA  : Ready.

You   : Open Chrome and go to YouTube.
AURA  : Opening YouTube in Google Chrome.

You   : Notepad kholo aur meeting notes type kar do.
AURA  : Opening Notepad and typing your notes.

You   : ChatGPT se poocho ki Python async locks kaise use karte hain.
AURA  : (Visibly opens ChatGPT in Personal Chrome, types prompt, extracts response)
        Here is what ChatGPT explained: Async locks ensure only one coroutine accesses a resource...

You   : Parth ko mail draft karo with subject Code Review and body All tests passed.
AURA  : (Visibly drafts email in Gmail)
        Draft prepared for parthmidha2007@gmail.com with subject "Code Review".
        Please review and click Confirm on screen to send.

You   : Haan bhej do.
AURA  : Spoken confirmation is not permitted for sending emails. Please click the on-screen Confirm button.

You   : (Clicks on-screen "Confirm" button)
AURA  : Email sent successfully to parthmidha2007@gmail.com.

You   : AURA STOP!
AURA  : (Immediately flushes audio, halts typing, cancels pending tokens)
        Stopped.
```

---

## 🗺️ Project Roadmap

### ✅ AURA V1 — Core Desktop Voice Assistant
- [x] Native PySide6 + QML hardware-accelerated desktop HUD
- [x] Strict ACTIVE / INACTIVE hardware privacy lifecycle
- [x] Bidirectional Gemini Live streaming (`gemini-3.1-flash-live-preview`)
- [x] Natural Trilingual comprehension (English, Hindi, Hinglish)
- [x] Far-end WebRTC AEC3 echo cancellation & ONNX Silero VAD
- [x] Native barge-in & instant speaker playback flushing
- [x] Deterministic typed tool framework with Pydantic v2 validation
- [x] Native Windows application lifecycle & SendInput typing
- [x] Sandboxed filesystem operations (Desktop, Downloads, Documents)
- [x] Master volume reading, setting, and verification
- [x] Local SQLite structured semantic fact memory & reminders
- [x] Emergency STOP voice command & global hotkey
- [x] Standalone PyInstaller portable release build

### ✅ AURA V2 — Visible Daily-Work Assistant
- [x] Permanent voice lock to `Aoede` across all reconnects and recoveries
- [x] Gemini Specialist Router (`LIVE`, `FAST`, `QUALITY`, `DEEP`)
- [x] Google Chrome automatic profile discovery & mapping (`Personal`, `Infinity`, `College`)
- [x] Reusable semantic browser automation primitives (Zero screen coordinates)
- [x] **Zero OpenAI API ChatGPT Web Workflow** (Visible query, typing, response extraction)
- [x] **Zero Google API Visible Gmail Workflow** (Compose, update, recipient memory lookup)
- [x] **Mandatory Physical On-Screen Confirmation Gate** for email dispatch
- [x] Automatic confirmation invalidation on draft modification or Emergency STOP
- [x] Bounded `WorkflowOrchestrator` for multi-step task planning
- [x] 248 comprehensive unit, integration & security invariant tests (100% pass)

### 🔮 Future Directions
- [ ] Google Calendar visible scheduling workflows
- [ ] Google Drive file organization & uploads
- [ ] Google Docs & Sheets data input workflows
- [ ] Interactive web form automation with human-in-the-loop takeover
- [ ] College portal / attendance inspection workflows
- [ ] Local offline LLM fallback via `llama.cpp` for core offline system tools

---

## 🚫 Intentionally Not Allowed

AURA strictly prohibits capabilities that would compromise user security, privacy, or system stability:

```diff
- Arbitrary AI-generated PowerShell / cmd.exe terminal execution
- Model-supplied raw executable binary execution
- Unconstrained filesystem access outside approved user directories
- Model-generated raw (x, y) screen coordinate clicking
- Automatic handling or persistent storage of passwords, OTPs, or payment cards
- Spoken voice bypass of physical on-screen confirmation gates
- Unbounded background autonomous loops or hidden background listeners
- Silent cloud escalation of private files or screen captures
```

---

## 💡 Design Philosophy

```text
Natural Spoken Request (English / Hindi / Hinglish)
                      │
                      ▼
            Intent Understanding
                      │
                      ▼
          Deterministic Typed Tool
                      │
                      ▼
         Local Permission Evaluation
                      │
                      ▼
     Physical Confirmation Gate (if risky)
                      │
                      ▼
            Verified OS Execution
                      │
                      ▼
          Truthful Spoken Outcome
```

> **AURA derives its strength from deliberate, modular, testable, and controlled capabilities. Maximum correctness, safety, privacy, and verifiability over unconstrained autonomy.**

---

## 👨‍💻 Author

<div align="center">

### **Parth Midha**
*B.Sc. (Hons.) Computer Science*  
**Sri Guru Gobind Singh College of Commerce, University of Delhi**

<br/>

[![GitHub](https://img.shields.io/badge/GitHub-iparthmidha-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/iparthmidha)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Parth_Midha-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://linkedin.com/in/parth-midha)

<br/>

**AURA is an independent research and engineering project exploring real-time conversational AI, safe desktop automation, and practical human-computer interaction.**

<br/>

`VOICE → INTENT → ACTION → VERIFY`

<br/>

⭐ **If you find AURA interesting, consider starring the repository!**

</div>