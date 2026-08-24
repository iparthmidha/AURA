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
  <img src="https://img.shields.io/badge/Platform-Windows_11-0078D4?style=for-the-badge&logo=windows11&logoColor=white" alt="Windows 11" />
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/Gemini-Live_AI-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini Live" />
  <img src="https://img.shields.io/badge/PySide6-Native_UI-41CD52?style=for-the-badge&logo=qt&logoColor=white" alt="PySide6" />
</p>

<p>
  <img src="https://img.shields.io/badge/Voice-English%20%7C%20Hindi%20%7C%20Hinglish-black?style=flat-square" alt="Voice Languages" />
  <img src="https://img.shields.io/badge/Safety-Permission_Gated-success?style=flat-square" alt="Safety" />
  <img src="https://img.shields.io/badge/Status-AURA_V1_Live-brightgreen?style=flat-square" alt="Status" />
  <img src="https://img.shields.io/badge/Build-Portable_EXE-blueviolet?style=flat-square" alt="Portable Build" />
</p>

<br/>

> **Talk naturally. Let AURA handle the machine.**

</div>

---

## ⚡ What is AURA?

**AURA** is a native Windows AI assistant built to go beyond answering questions.

It listens to natural voice commands, holds real-time conversations, understands English, Hindi and Hinglish, invokes strictly registered local tools, performs desktop actions, verifies important outcomes, and speaks back through a safety-first execution layer.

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
+ Barge-in while AURA is speaking
+ Verified execution instead of fake "Done" responses
+ Portable Windows build
```

AURA is built around one simple principle:

> **AI may decide what should happen. Local deterministic code decides whether it is allowed to happen.**

---

## ✨ Why AURA?

Most assistants can answer:

> *"How do I open Chrome?"*

AURA is designed to actually respond to:

> *"Open Chrome."*

...and then execute the action through a validated local tool, verify the result, and report what actually happened.

That distinction powers the entire project.

| Traditional Chat Assistant | AURA |
|---|---|
| Gives instructions | Executes supported actions |
| Mostly text-first | Voice-first |
| Generic tool calls | Typed and validated local tools |
| May assume success | Verifies important outcomes |
| Generic language interaction | English + Hindi + Hinglish |
| Model-controlled decisions | Deterministic local safety policy |
| Voice approval may be risky | Sensitive actions require physical confirmation |

---

## 🎙️ Real-Time Voice Core

AURA uses a persistent **Gemini Live** session for low-latency bidirectional voice interaction.

```mermaid
flowchart LR
    U["You"] --> MIC["Microphone"]
    MIC --> WEBRTC["WebRTC<br/>AEC • NS • AGC"]
    WEBRTC --> VAD["Silero VAD"]
    VAD --> LIVE["Gemini Live"]
    LIVE --> BRAIN["Intent & Conversation"]
    BRAIN --> TOOLS["AURA Tool Layer"]
    TOOLS --> OS["Windows / Files / Browser"]
    LIVE --> AUDIO["24 kHz Audio"]
    AUDIO --> SPK["Speaker"]
    SPK -. "AEC reference" .-> WEBRTC
```

### Voice behavior

- Persistent conversation while **ACTIVE**
- English, Hindi and Hinglish
- Real-time input and output transcription
- Natural multi-turn context
- Local and server-side barge-in
- Speaker output fed back into echo cancellation
- Temporary audio gaps do not terminate a speaking turn
- `turn_complete` does not terminate the Live session

---

## 🧠 AURA State Engine

AURA exposes a small deterministic public state machine:

```text
              ┌─────────────┐
              │  INACTIVE   │
              └──────┬──────┘
                     │ Activate
                     ▼
              ┌─────────────┐
              │  LISTENING  │
              └──────┬──────┘
                     │ Speech
                     ▼
              ┌─────────────┐
              │ PROCESSING  │
              └──────┬──────┘
                     │
                     ▼
              ┌─────────────┐
              │  EXECUTING  │
              └──────┬──────┘
                     │
                     ▼
              ┌─────────────┐
              │  SPEAKING   │
              └──────┬──────┘
                     │
                     └──────────────► LISTENING

Any runtime failure may transition to ERROR.
```

### Privacy invariant

> **INACTIVE means inactive.**

When AURA is inactive, microphone access is stopped and no background voice listening continues.

On Windows lock or sleep, the microphone is stopped and AURA returns to an inactive-safe state.

---

## 🛠️ What Can AURA Do?

### 🪟 Windows Control

AURA can:

- Open supported applications
- Focus running applications
- Gracefully close applications
- List open windows
- Read active-window metadata
- Type literal text into supported focused applications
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

AURA operates only inside approved user locations such as **Desktop, Downloads and Documents**.

It can:

- Find files using metadata
- Read file information
- Open files
- Reveal files in File Explorer
- Create folders
- Rename files and folders
- Move files and folders

Examples:

```text
"Downloads mein latest PDF dhundo."

"Open that file."

"Create a folder called Assignments."

"Move this file to Documents."
```

> File operations are sandboxed. Path traversal, sensitive system locations and arbitrary model-generated paths are rejected.

---

### 🌐 Browser Automation

AURA uses semantic browser automation instead of unrestricted coordinate clicking.

It can:

- Open browser pages
- Navigate to URLs
- Search the web
- Read basic page information
- Click supported semantic elements
- Type into supported fields
- Press Enter

AURA prefers targets such as:

```text
Role
Accessible Name
Label
Semantic Text
```

instead of arbitrary:

```text
X / Y screen coordinates
```

This makes browser automation more predictable and auditable.

---

### 🔊 System Audio

AURA can:

- Read the current master volume
- Set volume from `0–100`
- Mute system audio
- Unmute system audio
- Verify the resulting value

Examples:

```text
"Volume 30 percent kar do."

"Mute kar."

"Current volume kya hai?"
```

---

### 🧮 Utility Tools

AURA also includes lightweight utility capabilities such as:

- Runtime/status query
- Safe calculations
- Structured tool results

Examples:

```text
"What is your current status?"

"Calculate 144 divided by 12."
```

---

## 🛡️ Safety Is Part of the Architecture

AURA does **not** give the language model unrestricted access to the computer.

Every real action passes through a local safety boundary.

```mermaid
flowchart LR
    G["Gemini Intent"] --> R["Typed Tool Registry"]
    R --> V["Pydantic Validation"]
    V --> P["Permission Engine"]

    P -->|Safe| E["Execute"]
    P -->|Risky| C["Physical Confirmation"]
    C --> E
    P -->|Blocked| X["Reject"]

    E --> Z["Verify"]
    Z --> A["Audit Result"]
    A --> S["AURA Reports Outcome"]
```

### Core protections

```diff
+ Strongly typed Pydantic tool arguments
+ Local permission engine
+ Physical on-screen confirmation
+ Execution verification
+ Emergency STOP
+ Structured audit events
+ Application allowlisting
+ Sandboxed filesystem access
+ Safe browser schemes
+ No model-supplied executable paths
+ No arbitrary shell execution
+ No eval / exec
+ No random coordinate clicking
+ No automatic password / OTP / card handling
```

---

## ✅ Physical Confirmation

For confirmation-gated actions, saying:

```text
"yes"
"haan"
"do it"
"confirm"
```

is **not sufficient**.

The user must physically approve the pending action through AURA's desktop interface.

This prevents voice input, background speech, or model output from accidentally authorizing sensitive actions.

---

## 🚨 Emergency STOP

AURA includes an Emergency STOP mechanism designed to cancel active work immediately.

It can stop:

- Active tool execution
- Queued speaker output
- Pending confirmation
- Stale tool results
- Pending automated actions

The goal is simple:

> **The user always has the final word.**

---

## 🏗️ Architecture

```text
AURA
│
├── INPUT
│   ├── sounddevice / WASAPI
│   ├── WebRTC AEC + NS + AGC
│   └── Silero VAD
│
├── INTELLIGENCE
│   └── Gemini Live
│
├── TOOL SYSTEM
│   ├── ToolRegistry
│   ├── Pydantic Validation
│   ├── ToolCoordinator
│   └── Verification
│
├── SAFETY
│   ├── PermissionEngine
│   ├── ConfirmationEngine
│   ├── Emergency STOP
│   └── Audit Events
│
├── WINDOWS
│   ├── ApplicationManager
│   ├── WindowManager
│   ├── KeyboardManager
│   └── SystemAudioManager
│
├── FILESYSTEM
│   ├── PathResolver
│   └── FileSystemManager
│
├── BROWSER
│   └── Playwright BrowserController
│
└── UI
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
| Voice Activity Detection | **Silero VAD using ONNX** |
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

AURA deliberately keeps several boundaries strict.

- Raw microphone audio is not intentionally persisted
- Conversation audio and transcripts are treated as ephemeral runtime data
- API keys are never hardcoded into the repository
- Gemini credentials are stored using **Windows Credential Manager**
- File access is restricted through approved path resolution
- Passwords, OTPs and payment/security credentials are not automatically handled
- Inactive mode shuts down microphone access
- Arbitrary local system access is not exposed to the language model

---

## 🚀 Getting Started

### Requirements

```text
Windows 11
Python 3.12
uv
Google Gemini API key
Microphone
Speakers or headphones
```

### 1. Clone the repository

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

The API key is stored using Windows Credential Manager and is not committed to the repository.

### 4. Start AURA

```powershell
uv run aura
```

AURA starts **INACTIVE** by design.

Activate it from the desktop interface only when you want microphone access.

---

## 📦 Portable Windows Build

AURA can also be packaged as a portable Windows application.

```text
dist/
└── AURA/
    ├── AURA.exe
    └── _internal/
```

> **Keep `AURA.exe` and `_internal` together.**

`AURA.exe` is part of the complete portable folder and is not intended to be separated from its runtime files.

No global installation is required.

---

## 🧪 Testing

Run the complete test suite:

```powershell
uv run pytest -v
```

The project contains automated coverage for areas including:

- State transitions
- Audio lifecycle
- Gemini Live session handling
- Speaker playback
- Barge-in
- Tool schema validation
- Permission policies
- Physical confirmations
- Tool coordination
- Windows application resolution
- Filesystem sandboxing
- Browser tools
- System volume
- Security invariants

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

# 🗺️ Roadmap

## ✅ AURA V1 — Core Desktop Assistant

- [x] Native Windows desktop shell
- [x] Strict ACTIVE / INACTIVE privacy
- [x] Real-time Gemini Live voice
- [x] English / Hindi / Hinglish interaction
- [x] Persistent multi-turn conversation
- [x] Barge-in and interruption
- [x] Safe typed tool framework
- [x] Physical confirmation system
- [x] Windows application control
- [x] Keyboard input
- [x] Window management
- [x] Sandboxed file operations
- [x] Semantic browser automation
- [x] System volume control
- [x] Emergency STOP
- [x] Execution verification
- [x] Portable Windows build

---

## 🔥 AURA V2 — Daily Assistant

AURA V2 will evolve the project from a command-oriented desktop assistant into a practical everyday computer assistant.

### Voice & Intelligence

- [ ] Fixed, consistent AURA voice across every session
- [ ] Automatic specialist-model routing
- [ ] Lightweight model for simple tasks
- [ ] Higher-quality models for writing and productivity
- [ ] Deep-reasoning model only when genuinely required
- [ ] Keep desktop execution separate from expensive reasoning

### Browser Intelligence

- [ ] Google Chrome as AURA's default browser
- [ ] Personal Chrome profile awareness
- [ ] Infinity Chrome profile awareness
- [ ] College Chrome profile awareness
- [ ] Remember current browser/profile context during a task
- [ ] Reuse relevant existing browser tabs where possible
- [ ] Prevent unnecessary duplicate tabs
- [ ] Use Edge only when explicitly requested

### Daily Productivity

- [ ] Understand high-level everyday tasks
- [ ] Ask only for genuinely missing details
- [ ] Convert casual conversation into structured task briefs
- [ ] Bounded multi-step task orchestration
- [ ] Professional email drafting
- [ ] Better rewriting and summarization
- [ ] Cross-application workflows

### Visible Computer Use

- [ ] **"ChatGPT se karwa"**
- [ ] Open ChatGPT visibly in Chrome
- [ ] Convert conversation into a clean prompt
- [ ] Type the prompt visibly on screen
- [ ] Submit it visibly
- [ ] Retrieve the response
- [ ] Continue with natural follow-up prompts

### Gmail Workflows

- [ ] Open Gmail in the requested Chrome profile
- [ ] Create visible email drafts
- [ ] Type recipient, subject and body visibly
- [ ] ChatGPT → Gmail cross-application workflow
- [ ] Edit drafts through natural commands
- [ ] Physical confirmation before sending
- [ ] Verify successful send before reporting completion

> **AURA V2 is intentionally designed around visible computer use. When AURA performs work on websites, the user should be able to watch the action happen on screen.**

---

## 🔮 Future Direction

Once the Daily Assistant foundation is stable, AURA can expand into:

- Google Calendar workflows
- Google Drive workflows
- Google Docs and Sheets interaction
- Web form assistance
- College portal workflows
- Better task and reminder management
- More advanced cross-application workflows
- Additional specialist AI providers
- Optional local/offline intelligence

The goal is not to make AURA uncontrollably autonomous.

The goal is to make it **useful enough to become a real daily assistant**.

---

## 🚫 Intentionally Not Allowed

AURA avoids capabilities that would weaken its safety model.

```diff
- Arbitrary CMD or PowerShell execution from AI
- Model-supplied executable paths
- Arbitrary filesystem access
- Silent destructive actions
- Random coordinate clicking
- Automatic password handling
- Automatic OTP handling
- Automatic payment/card handling
- Invisible final-action approval
- Unbounded autonomous loops
- Screen-reading / desktop vision in the current scope
```

---

## 💡 Design Philosophy

AURA is not intended to become an unrestricted autonomous bot.

It is being built as a **controlled personal computer agent**.

```text
Natural Conversation
        │
        ▼
      Intent
        │
        ▼
Typed Local Tool / Workflow
        │
        ▼
    Validation
        │
        ▼
Permission / Confirmation
        │
        ▼
     Execution
        │
        ▼
   Verification
        │
        ▼
Truthful Response
```

### The core principle

> **Model intelligence + deterministic execution + user control.**

That is AURA.

---

## 👨‍💻 Built By

<div align="center">

### **Parth Midha**

B.Sc. (Hons.) Computer Science  
Sri Guru Gobind Singh College of Commerce  
University of Delhi

<br/>

**AURA is a personal project built to explore real-time conversational AI, safe desktop automation and practical human-computer interaction.**

<br/>

### `VOICE → INTENT → ACTION → VERIFY`

<br/>

⭐ **If AURA looks interesting, consider starring the repository.**

</div>
