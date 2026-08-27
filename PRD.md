# AURA — Product Requirements Document

## 1. Product Overview
**AURA** is an advanced, voice-first, native Windows 11 desktop AI assistant inspired by practical JARVIS-like human-machine interaction. AURA operates the user's computer through controlled, deterministic system tools, conducts multi-step workflows, manages local applications and files, answers questions, and performs research.

AURA is explicitly **not**:
* A website or web application.
* A browser-based chatbot.
* A text-first conversational assistant.

AURA is built specifically for native desktop interaction on Windows 11, combining a local-first intelligence engine with on-demand cloud augmentation to deliver high responsiveness, offline utility, strict privacy, and deterministic computer control.

---

## 2. Vision
AURA's vision is to serve as an indispensable, calm, and capable desktop co-pilot that bridges natural human voice communication and low-level operating system control. Rather than forcing the user to type into chat windows or navigate complex menus, AURA executes intent seamlessly via speech, observes screen context only when authorized, and carries out complex tasks while upholding user sovereignty, security, and data privacy.

---

## 3. Goals
* **True Voice-First Experience:** Zero dependence on text chat inputs; full conversational lifecycle handled via natural speech with barge-in / interruption capability.
* **Deterministic & Safe Computer Control:** Broad operating system interaction (applications, files, system settings, UI automation, browser navigation) governed by registered, validated tools.
* **Local-First & Hybrid Intelligence:** Instantaneous local execution for routine commands, lightweight language understanding, and offline resilience, augmented selectively with cloud LLMs for complex reasoning.
* **Uncompromising Privacy & Transient Processing:** Absolute prohibition on persistent storage of raw voice audio or raw conversation transcripts; all long-term memory is locally stored as structured semantic facts.
* **Granular Safety & Physical Confirmation:** Multi-tiered confirmation model requiring visible on-screen user confirmation for risky, destructive, or financial actions to prevent voice spoofing or accidental triggers.
* **Native Windows Integration:** Fluid execution within Windows 11 as a dedicated desktop client.

---

## 4. Non-Goals
* **No Mobile Companion App:** No iOS or Android ecosystem support in initial versions.
* **No Smart Home / IoT Control:** Out-of-scope for desktop-centric v1.
* **No Text-Based Chat Interface:** AURA will not provide a traditional messaging/typing canvas for user queries.
* **No Continuous Passive Surveillance:** AURA will not record ambient audio, log keystrokes, or monitor screens passively while idle or inactive.
* **No Arbitrary Unrestricted Shell Execution:** AURA will not allow AI models to silently run unvetted terminal or PowerShell scripts.
* **No Multi-Tenant / Multi-User Separation:** AURA v1 is designed as a single-user native workstation assistant.
* **No Recurring Scheduled Cron Automation:** Basic timers, alarms, and one-shot reminders are supported, but complex recurring scheduling is out of scope for v1.

---

## 5. Target Platform
* **Operating System:** Windows 11 (64-bit).
* **Environment:** Native desktop application execution.
* **Hardware Profile:** Modern workstation / PC with standard microphone, speaker/headphone output, and local compute resources capable of running optimized local inference models alongside standard desktop workloads.

---

## 6. Core User Experience
AURA's core user experience is governed by an explicit **ACTIVE / INACTIVE** master state:

```
                  ┌────────────────────────┐
                  │        INACTIVE        │
                  │ (Hardware & Mic Off)   │
                  └───────────┬────────────┘
                              │
               User Activates │ User Deactivates /
               (Toggle / UI)  │ Lock / Sleep
                              ▼
                  ┌────────────────────────┐
                  │         ACTIVE         │
                  │   (Continuous Voice)   │
                  └────────────────────────┘
```

### INACTIVE State (Default & Safe Mode)
* Microphone access is completely severed / disabled.
* No audio capture or buffering.
* No wake-word listening engine running.
* No passive background listening.
* No screen capture or monitoring.
* No background audio processing.

### ACTIVE State (Live Assistant Mode)
* Microphone is actively capturing user speech.
* No wake-word required; the user speaks naturally as if conversing with an in-room assistant.
* AURA operates in the background or foreground as requested while remaining responsive to spoken input.
* Speech recognition runs continuously until explicitly placed in INACTIVE state or triggered by system events (lock/sleep).

---

## 7. Voice Interaction

### Persona & Style
* **Acoustic Character:** Masculine, professional, calm, resonant, JARVIS-like voice tone.
* **Verbal Cadence:** Concise, direct, confident, and professional.
* **Elaboration Policy:** Provide minimal, high-signal responses by default. Elaborate and provide comprehensive explanations only when explicitly requested by the user.
* **Action Confirmations:** Use short acknowledgments upon completion (e.g., *"Done."*, *"Chrome is open."*, *"File moved."*).

### Linguistic Capabilities & Comprehension
* **Supported Idioms:** English, Hinglish, colloquial phrasing, technical jargon, slang, and everyday conversational idioms.
* **Profanity Handling:** AURA must comprehend profanity when spoken by the user to parse intent accurately, but AURA's own spoken responses must remain strictly professional and courteous.
* **Handling Unclear Audio:** If an utterance is unintelligible or muffled, AURA must never guess confidently. It must calmly request clarification (e.g., *"I didn't catch that. Could you repeat?"*).
* **Handling Ambiguous Instructions:** If an intent has multiple valid interpretations, AURA must ask a focused clarifying question rather than choosing an action at random.

### Interruption & Barge-In
* When AURA is speaking (TTS output active), the user must be able to interrupt at any moment by speaking.
* Upon detecting incoming user speech during speech output:
  1. Audio playback must immediately cease.
  2. TTS generation pipeline must cancel immediately.
  3. AURA transitions instantly to the `LISTENING` state to parse the user's new utterance.

### Speech-to-Text & Live Voice Architecture
* **Primary Conversational Engine:** Google GenAI Live Bidirectional Audio/Text Session (`gemini-3.1-flash-live-preview`) with locked `Aoede` voice.
* **Specialist Model Routing:** `LIVE` (real-time chat & OS tools), `FAST` (`gemini-2.5-flash`), `QUALITY` (`gemini-2.5-pro`), and `DEEP` (`gemini-2.5-pro` reasoning).
* **Fallback Cloud Speech-to-Text:** Google GenAI Cloud Audio Transcription (`gemini-3.7-flash`), transmitting completed volatile speech utterances over TLS for transcription.
* **Offline Fallback Candidate:** Local `faster-whisper` (`large-v3-turbo`) inference.
* **Privacy & Transient Processing:** Spoken audio is converted to in-memory WAV bytes strictly upon utterance completion, processed ephemerally, and discarded immediately after transcription without local disk persistence.

---

## 8. Assistant State Model
AURA exposes a deterministic finite-state machine (FSM) visible through its primary UI:

```
 ┌──────────┐
 │ INACTIVE ├─────────────┐
 └────┬─────┘             │
      │ Activate          │
      ▼                   │
 ┌──────────┐             │
 │LISTENING ◄─────────┐   │
 └────┬─────┘         │   │
      │ Utterance End │   │
      ▼               │   │
 ┌──────────┐         │   │ Deactivate /
 │PROCESSING│         │   │ Windows Lock /
 └────┬─────┘         │   │ Sleep
      │ Tool Needed   │   │
      ├───► ┌───────────┴─┴─┐
      │     │   EXECUTING   │
      │     └───────┬───────┘
      │ Response    │ Done
      ▼             ▼
 ┌──────────────────┐
 │     SPEAKING     │
 └────────┬─────────┘
          │ Finished / Interrupted
          ▼
     (LISTENING)
```

### Primary States Defined:
1. **INACTIVE:** Complete hardware and audio shutdown. Zero listening.
2. **LISTENING:** Audio stream actively processed for speech input.
3. **PROCESSING:** Acoustic transcription complete; AI reasoning, tool routing, or response synthesis underway.
4. **EXECUTING:** Deterministic tool invocation or automated operating system interaction in progress.
5. **SPEAKING:** Synthesized TTS voice response playing through output device.
6. **ERROR:** Exception encountered, invalid tool execution, or network timeout; visual/audio status clearly reported.

---

## 9. Intelligence Strategy
AURA follows a pragmatic, high-reliability engineering principle: **use the best, simplest, most reliable technology for each job**.

```
                   ┌─────────────────────────┐
                   │   User Voice Request    │
                   └────────────┬────────────┘
                                │
                                ▼
                   ┌─────────────────────────┐
                   │ Deterministic Command?  │
                   └────┬───────────────┬────┘
                   YES  │               │ NO
                        ▼               ▼
         ┌─────────────────────┐  ┌─────────────────────────┐
         │ Direct Tool Route   │  │   Gemini Cloud Brain    │
         │ (Zero Model Latency)│  │ (Reasoning, Function    │
         └─────────────────────┘  │  Calling, Web Grounding)│
                                  └────────────┬────────────┘
                                               │
                                               ▼
                                  ┌─────────────────────────┐
                                  │   Local Tool Registry   │
                                  │ (Validated System Tools)│
                                  └─────────────────────────┘
```

### Routing & Intelligence Principles:
1. **Deterministic Fast-Path:** Simple commands with unambiguous mappings (e.g., *"Mute system"*, *"Open Notepad"*, *"Take screenshot"*) bypass AI models and trigger registered local tools directly.
2. **Cloud AI Primary Intelligence:** Complex conversational reasoning, intent classification, clarifying dialogue, web grounding, and structured function calling are handled via Gemini Cloud models.
3. **Local Tool Execution Boundary:** Cloud AI models never execute arbitrary code or operating system actions directly; all actions are mediated through AURA's local typed Pydantic tool layer with mandatory safety/confirmation gates.
4. **Offline Resilience:** Local operating system controls, file access, and memory inspection remain available offline. Optional local LLM and local STT capabilities are preserved as fallback capabilities rather than mandatory core V1 dependencies.

---

## 10. Offline / Online Behavior

| Capability | Offline (No Internet) | Online (Internet Connected) |
| :--- | :--- | :--- |
| **System & App Control** | Full functionality (Deterministic tools / Local fallback) | Full functionality |
| **File Operations** | Full functionality | Full functionality |
| **Local Device Memory** | Full functionality | Full functionality |
| **Screen Analysis** | Supported (via local tools) | Supported (Cloud vision or local tools) |
| **Conversational Reasoning**| Offline fallback notice / Optional local model | Full Gemini cloud intelligence |
| **Web Search & Browsing** | Gracefully disabled with clear audio notice | Full functionality via Gemini grounding & Playwright |
| **Speech-to-Text** | Optional offline Whisper fallback | Primary Gemini cloud transcription |

**Offline Resilience Principle:** Disconnection from the internet must never brick or disable AURA's local operating system capabilities.

---

## 11. Computer Control
AURA provides controlled, broad operating system automation through native Windows APIs and dedicated automation interfaces:

### Applications
* Launch installed applications by name or system URI.
* Gracefully terminate running applications.
* Switch focus between active desktop windows.
* Perform supported accessibility/UI automation commands within active applications.

### Files and Directories
* Locate files across local file systems based on filename, extension, or modification dates.
* Open files in their default system handlers.
* Create directories, copy items, move items, and rename files.
* **Deletion:** Permanently deleting files or directories strictly requires confirmation.

### Keyboard and Mouse Automation
* Simulate standard keystrokes, modifier combinations, and global keyboard shortcuts.
* Move cursor to coordinate targets or identified UI elements.
* Click, double-click, right-click, drag, and scroll through documents and windows.

### Windows System Controls
* Adjust master volume, mute/unmute audio devices.
* Adjust screen brightness settings.
* Query and toggle Wi-Fi and Bluetooth adapters where supported by Windows APIs.
* Capture desktop screenshots or active window snips.
* Lock the active Windows workstation.
* **Power Operations:** System shutdown and restart require explicit confirmation.

### Application Lifecycle Management
* Install and uninstall local Windows applications (e.g., via package managers or installers).
* **Policy:** Application installation and uninstallation strictly require explicit confirmation.

---

## 12. Tool-First Execution
AURA strictly rejects arbitrary unconstrained code execution in favor of a **Registered Tool Architecture**:

```
 [User Request] ──► [AI / Intent Router]
                          │
                          ▼
                 [Select Registered Tool]
                          │
                          ▼
                 [Parameter Validation]
                          │
                          ▼
                 [Permission Check] ──► (Trigger Confirmation if Risky)
                          │
                          ▼
                 [Deterministic Execution]
                          │
                          ▼
                 [Post-Action Verification] ──► [Report Result]
```

### Tool Pipeline Rules:
1. **Scope Encapsulation:** Every tool has a strictly typed input schema, isolated scope, and defined capability boundary.
2. **Explicit Verification:** After invoking an action (e.g., moving a file or launching an app), AURA must verify the outcome via system checks rather than hallucinating success.
3. **Failure Propagation:** If a tool invocation fails, the exact failure reason must be surfaced clearly to the user with a recommended recovery path.

---

## 13. Browser & Internet

### Web Search & Verification
* Web access is triggered only when the user explicitly asks for online research, fresh information, or when the task inherently requires live network data.
* **Source Scrutiny:** AURA must not rely blindly on a single search snippet; it must cross-reference and verify information when answering factual or temporal queries.

### Browser Automation Scope
AURA supports controlled browser automation across standard Windows web browsers:
* Opening URLs, searching search engines, and opening/closing/switching tabs.
* Reading DOM text, extracting article contents, and summarizing long-form web pages.
* Locating clickable controls, clicking navigation links, and filling non-sensitive search/form fields.

---

## 14. Screen Awareness
* **On-Demand Activation Only:** Screen access is strictly inactive by default. It is activated only when the user explicitly commands AURA to inspect the screen (e.g., *"Look at this"*, *"What does this error message say?"*, *"Click the red submit button"*).
* **Temporary & Task-Scoped:** Screen capture exists solely for the duration of the immediate analysis task and is discarded immediately after execution.
* **Separation of Sight and Action:** Permission to **SEE** the screen does not imply authorization to **ACT** on the screen. Any resulting risky action identified via screen analysis still requires separate confirmation.
* **No Persistent Recording:** No background screen capture, video recording, or frame caching is permitted.

---

## 15. Files & Applications
* AURA operates within standard user filesystem privileges.
* System-critical directories (e.g., `C:\Windows\System32`) are protected by default safety barriers to prevent accidental modification or deletion.
* File operations prioritize user document and workspace directories (`Downloads`, `Documents`, `Desktop`, custom user folders).

---

## 16. Permissions & Confirmation Model

### Action Risk Classification

```
┌─────────────────────────────────────────────────────────────┐
│                       ACTION CATEGORIES                     │
├──────────────────────────────┬──────────────────────────────┤
│       ROUTINE / SAFE         │      SENSITIVE / RISKY       │
│  (Autonomous Execution)      │    (Mandatory Confirmation)  │
├──────────────────────────────┼──────────────────────────────┤
│ • Launching applications     │ • Deleting files/folders     │
│ • Window focus/management    │ • System shutdown / restart  │
│ • Reading files & clipboard  │ • Software install/uninstall │
│ • System volume/brightness   │ • Executing shell commands   │
│ • Web searches & browsing    │ • Final email / message send │
│ • Taking screenshots         │ • Financial checkout/payment │
│ • Setting timers & reminders │ • Entering passwords / OTPs  │
└──────────────────────────────┴──────────────────────────────┘
```

### Confirmation Protocol
1. **Physical On-Screen Requirement:** For any action classified as Sensitive / Risky, **spoken voice confirmation alone is strictly prohibited**. A prominent, physical on-screen UI prompt must be displayed and clicked by the user.
   * *Rationale:* Prevents unauthorized authorization from nearby ambient voices, media playback, or acoustic spoofing.
2. **Workstation Lock Barrier:** All sensitive actions, screen captures, and confirmations are blocked while the Windows workstation is locked.
3. **Sensitive Form Data:** Passwords, OTP codes, credit card details, and crypto/security keys require explicit one-time permission per instance. AURA must never assume ongoing or blanket permission.

---

## 17. Terminal / PowerShell Safety
* **No Blind Shell Access:** AURA does not maintain an open, unrestricted command shell for arbitrary LLM execution.
* **Restricted Shell Capability:** When a task genuinely requires a terminal/PowerShell command:
  1. AURA must construct the specific, readable command.
  2. The UI must display the exact command string and explain its purpose in plain language.
  3. Execution is blocked until the user explicitly confirms via the physical on-screen dialog.
* **Strict Blacklist:** The following command types are blocked by default:
  * Destructive disk commands (`Format`, `Diskpart`, partition wiping).
  * System security bypasses, UAC disabling, or firewall shutdown.
  * Encoded / obfuscated command strings (e.g., base64 encoded PowerShell scripts).
  * Silent background download-and-execute one-liners.

---

## 18. Multi-Step Tasks
AURA plans and executes multi-step workflows autonomously across safe intermediate steps, pausing only when reaching critical confirmation gates.

### Example Workflow:
> *"Find my latest resume in Downloads, rename it to Resume_2026.pdf, open Gmail in Chrome, compose a message to recruiter@example.com, and attach the resume."*

```
 1. [Autonomous] Search Downloads for latest resume matching criteria.
 2. [Autonomous] Rename file to Resume_2026.pdf.
 3. [Autonomous] Launch Chrome and navigate to Gmail.
 4. [Autonomous] Open Compose modal and populate recipient and attachment.
 5. [CONFIRMATION GATE] Present on-screen review dialog before clicking "Send".
 6. [Execution] Dispatch email only upon physical user confirmation.
```

* **Error Recovery:** If an intermediate safe step fails, AURA attempts an obvious safe fallback (e.g., retrying a file search with broader match). If ambiguous, it pauses and asks the user for guidance.

---

## 19. Background Tasks & Timers
* **Background Processing:** AURA may execute long-running downloads, file moves, or multi-step queries in the background while the user continues other desktop activities.
* **Completion Alerts:** When a background task completes or fails, AURA delivers a concise audio notice and visual notification.
* **Supported Time Utilities:** Timers, alarms, and one-shot reminders.
* **Out-of-Scope:** Complex recurring cron-style scheduling.

---

## 20. Memory Architecture

```
 ┌─────────────────────────────────────────────────────────────┐
 │                      MEMORY BOUNDARIES                      │
 ├──────────────────────────────┬──────────────────────────────┤
 │      ALLOWED IN MEMORY       │      STRICTLY PROHIBITED     │
 ├──────────────────────────────┼──────────────────────────────┤
 │ • Volatile session context   │ • Persistent raw audio       │
 │ • Extracted structured facts │ • Raw conversation logs     │
 │   (e.g., preferred_browser)  │ • Passwords, OTPs, API keys  │
 │ • User workflow preferences  │ • Credit card / banking data │
 │ • Explicitly saved notes     │ • Continuous screen history  │
 └──────────────────────────────┴──────────────────────────────┘
```

### Structured Long-Term Memory
* Stored strictly locally on the user's workstation.
* Stores semantic key-value pairs and structured facts extracted from interaction (e.g., `preferred_ide: "VS Code"`, `project_directory: "C:\projects"`).
* **Memory Management Commands:**
  * *"What do you remember about me?"* (Lists stored facts).
  * *"Forget my work email."* (Deletes specific record).
  * *"Clear all memory."* (Purges local memory database).
* **Settings UI:** Provides a dedicated visual interface to view, edit, search, and delete individual memory records.

---

## 21. Privacy & Cloud Boundaries
1. **No Cloud Ingestion of Local Files by Default:** Local files, screen captures, and clipboard data are processed locally whenever possible.
2. **Explicit Cloud Consent:** If a complex task mandates sending a screenshot or document snippet to a cloud AI model for advanced reasoning, AURA must notify the user and obtain explicit permission first.
3. **Zero Audio Uploads:** Raw audio streams are never sent to third-party cloud data-mining pipelines.

---

## 22. Audit & Logging
* **Local Audit Log:** AURA maintains a persistent, append-only local event log recording system actions (e.g., `[2026-08-22 20:30] Launched application: Chrome`, `[2026-08-22 20:32] Deleted file C:\temp\test.txt (Confirmed by user)`).
* **Audit Log Boundary:** The audit log records executed actions and tool outcomes only; it must never be used to reconstruct verbatim conversational transcripts.
* **Technical Error Logs:** Crash reports and error traces are stored locally without containing raw audio or conversation text.

---

## 23. Safety & Emergency Stop
AURA incorporates an instantaneous, global **Emergency Stop**:
* **Triggers:** Spoken command (e.g., *"AURA, stop!"*, *"Emergency stop!"*) OR a dedicated, configurable global keyboard shortcut.
* **Execution:**
  1. Immediately halts all active tool execution and subprocesses.
  2. Releases all simulated keyboard and mouse hooks.
  3. Cancels all pending API and background tasks.
  4. Returns AURA instantly to a safe `LISTENING` or `INACTIVE` state.

---

## 24. UI Requirements
* **Visual Reference:** All visual styling, typography, spacing, color tokens, and elevation must adhere to the design system established in [DESIGN.md](file:///c:/projects/AURA/DESIGN.md).
* **Voice-First Paradigm:** The UI is not a chat canvas. There is no text-input box for typing messages. Conversational and user prompt input is strictly voice-only. GUI interaction is permitted exclusively for safety confirmations, settings configuration, memory management, and standard application controls.
* **Main Window Components:**
  * Prominent indicator of AURA's current state (`INACTIVE`, `LISTENING`, `PROCESSING`, `EXECUTING`, `SPEAKING`, `ERROR`).
  * Real-time transcript display of the most recent recognized user utterance.
  * Concise display of AURA's latest response.
  * Active task progress tracker and pending confirmation dialogs.
* **Window Lifecycle & Background Operation:** AURA may continue operating while its window is minimized, unfocused, or running in the background. However, closing the main AURA window with the close (`X`) button must fully terminate and exit AURA, safely stopping all active and background operations rather than minimizing to the system tray.
* **System Tray:** The system tray menu must contain ONLY a single action: *"Open AURA"*. No additional tray actions (such as Activate/Deactivate, Settings, Quit, or other controls) are permitted.

---

## 25. Settings Interface
The dedicated Settings panel allows configuration of:
* **Audio Input:** Microphone selection, input sensitivity, and audio test meters.
* **Audio Output:** Speaker selection, master voice volume, and TTS parameters.
* **Intelligence Providers:** Local model selection, cloud AI provider toggles, and API key management.
* **Startup & Lifecycle:** Toggle for launch on Windows startup.
* **Hotkeys:** Configurable global keyboard shortcuts for activation and Emergency Stop.
* **Permissions:** Tool execution boundaries and confirmation thresholds.
* **Memory Management:** Visual editor for structured memories (view, edit, delete individual items, clear all).
* **Audit Log Viewer:** Searchable viewer for local action logs.

---

## 26. Lifecycle / Startup / Sleep / Lock
* **Windows Startup:** Launching with Windows is an optional setting. If enabled, AURA **always boots in the INACTIVE state**. It must never start listening automatically on boot.
* **Workstation Lock & Sleep Events:**
  * When Windows is locked or enters sleep, AURA immediately halts listening, releases the microphone, and pauses any active automation.
  * Upon workstation unlock or resume, AURA **remains INACTIVE**. It must not automatically restore the previous ACTIVE state.

---

## 27. Extensibility
* **Pluggable Tool Architecture:** Modular tool registration allowing seamless addition of future integrations (e.g., Spotify, Gmail, GitHub, IDEs, specialized Windows apps) without refactoring the core execution engine.
* **Swappable AI & TTS Layers:** Standardized provider interfaces ensuring local LLMs, cloud LLMs, speech-to-text engines, and text-to-speech engines can be updated or replaced independently.

---

## 28. Distribution & Packaging
* **Target Artifact:** Self-contained Windows installer and executable (`.exe`).
* **Desktop Integration:** Automatic Start Menu shortcut creation and standard Windows uninstaller.
* **End-User Experience:** Zero requirement for end-users to install Python, manage virtual environments, or launch via command terminals.

---

## 29. V1 & V2 Scope
* **Native Desktop Client:** Voice-first Windows 11 client with PySide6 / QML.
* **ACTIVE / INACTIVE Lifecycle:** Complete microphone isolation when inactive; auto-inactivation on Windows lock/sleep.
* **Gemini Live & Specialist Routing:** Live bidirectional voice locked to `Aoede` (`gemini-3.1-flash-live-preview`) + Specialist routing (`LIVE`, `FAST`, `QUALITY`, `DEEP`).
* **Local Tool Execution Engine:** Applications (`pywinauto`/`win32`), sandboxed filesystem (`PathResolver`), system volume/settings, and Playwright browser control.
* **AURA V2 Daily-Work Workflows:**
  * Zero-OpenAI-API ChatGPT web workflow: opens target Chrome profile, types prompt visibly, extracts response.
  * Zero-Google-API Gmail web workflow: opens target Chrome profile, composes draft visibly, enforces physical on-screen button confirmation gate for sending.
  * Google Chrome real profile discovery (`Personal`, `Infinity`, `College`) and window reuse.
* **Multi-Step Task Planner:** Bounded task orchestrator with Emergency Stop cancellation.
* **Local Structured Memory & Audit:** SQLite semantic fact memory with secret redaction and persistent action audit logging.
* **Emergency Stop:** Immediate cessation of speech, keystrokes, browser actions, and task execution via hotkey or voice.

---

## 30. Future Scope (Post-V1)
* Biometric voice-owner identification and authorization.
* Multi-user account profiles.
* Extended third-party service plugins (Spotify, Smart Home, GitHub, Calendar).
* Advanced multi-monitor screen spatial reasoning.
* Mobile notification relay.

---

## 31. Functional Requirements
* **FR-01 (Voice Input):** Capture and transcribe user voice continuously while in ACTIVE state without requiring wake-words.
* **FR-02 (State Visibility):** Visually indicate exact assistant state across all 6 core states.
* **FR-03 (Interruption):** Immediately terminate audio playback and TTS generation upon user speech detection during output.
* **FR-04 (Tool Execution):** Validate and execute registered deterministic system tools for local OS actions.
* **FR-05 (Confirmation Enforcement):** Require physical on-screen button confirmation for all destructive, financial, security-critical, or external communication actions.
* **FR-06 (Emergency Stop):** Abort all operations and release hardware locks immediately upon trigger.
* **FR-07 (Memory Isolation):** Extract and store structured semantic preferences locally; strictly reject storage of raw audio and transcripts.
* **FR-08 (System Lock Response):** Transition to INACTIVE and release microphone instantly upon Windows workstation lock.

---

## 32. Non-Functional Requirements
* **NFR-01 (Acoustic Latency):** Sub-second response latency for deterministic local commands from utterance completion to tool dispatch.
* **NFR-02 (Reliability):** 100% deterministic failure reporting; zero hallucinated tool successes or fabricated system states.
* **NFR-03 (Security & Safety):** Zero unauthorized elevated command execution; physical confirmation required for shell execution and sensitive data handling.
* **NFR-04 (Resource Efficiency):** Low idle CPU and RAM footprint while in ACTIVE and INACTIVE states.
* **NFR-05 (UI Compliance):** Strict adherence to visual design tokens, typography, and spacing defined in [DESIGN.md](file:///c:/projects/AURA/DESIGN.md).

---

## 33. Acceptance Criteria
* [ ] Assistant transitions cleanly between INACTIVE, LISTENING, PROCESSING, EXECUTING, SPEAKING, and ERROR states.
* [ ] When INACTIVE, the microphone is completely unhooked and inactive.
* [ ] Spoken user commands trigger correct registered tools with post-action verification.
* [ ] Destructive file deletion, system reboot/shutdown, and shell execution display an on-screen confirmation modal that cannot be authorized by voice alone.
* [ ] Speaking while AURA is talking immediately stops AURA's voice output and resumes user input capture.
* [ ] Disconnecting internet leaves local OS tools, local memory, and local queries fully functional.
* [ ] No raw audio files or verbatim conversation transcripts exist anywhere on the local filesystem.
* [ ] Memory queries ("What do you remember about me?") return accurate local structured facts, and items can be deleted via voice or Settings UI.
* [ ] Emergency Stop immediately halts active mouse/keyboard automation and background execution.
* [ ] Locking Windows immediately disables microphone capture and places AURA in an INACTIVE state upon unlock.

---

## 34. Technical Decisions & Architecture Baseline
The core programming languages, frameworks, runtimes, and libraries are governed by [TECH_STACK.md](file:///c:/projects/AURA/TECH_STACK.md) and [ARCHITECTURE.md](file:///c:/projects/AURA/ARCHITECTURE.md):
* **Primary V1 Baseline:** Python 3.12, `uv`, PySide6 / QML, `sounddevice`, `pywebrtc-audio`, Silero VAD, Google GenAI SDK (`google-genai`, `gemini-3.7-flash`), Pydantic v2, `pywinauto`, `pywin32`, Playwright, `mss`, SQLite / SQLAlchemy / Alembic, `keyring` (Windows Credential Manager), `pytest`.
* **Optional / Offline Fallback Candidates:** `faster-whisper` (`large-v3-turbo` with CTranslate2), `llama.cpp` (`llama-server`), local TTS engines (Qwen3-TTS / Kokoro ONNX).
* **Decisions Evaluated in Respective Stages:**
  1. **TTS Engine Selection (Stage 4):** Evaluated pragmatically across cloud audio, Qwen3-TTS, and Kokoro ONNX based on latency, acoustic quality, implementation simplicity, and reliability.
  2. **Default Global Keyboard Shortcuts:** Final key combinations for assistant toggle and Emergency Stop.
  3. **Acoustic & VAD Calibration:** Ongoing tuning of Silero VAD sensitivity thresholds for edge environments.
