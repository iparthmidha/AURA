# AURA — Technical Architecture Specification

This document defines the authoritative V1 technical architecture for AURA. It establishes the system topology, component responsibilities, process boundaries, authoritative state engine, voice pipeline, security model, data flows, and subsystem dependency rules prior to implementation.

---

## 1. Document Authority & Architectural Principles

### 1.1 Source-of-Truth Hierarchy
This document operates strictly under the established AURA governance hierarchy:
1. **[PRD.md](file:///c:/projects/AURA/PRD.md):** Absolute product source of truth (behavior, scope, privacy, safety).
2. **[DESIGN.md](file:///c:/projects/AURA/DESIGN.md):** Visual design-language source of truth (tokens, restraint, desktop aesthetics).
3. **[TECH_STACK.md](file:///c:/projects/AURA/TECH_STACK.md):** Approved technology source of truth (locked runtimes, engines, frameworks).
4. **[AGENTS.md](file:///c:/projects/AURA/AGENTS.md):** Engineering execution source of truth (lifecycle, testing, stop rules).
5. **[ARCHITECTURE.md](file:///c:/projects/AURA/ARCHITECTURE.md):** Technical design and component architecture source of truth.
6. **[README.md](file:///c:/projects/AURA/README.md):** Human-facing overview.

### 1.2 Core Architectural Priorities
Every subsystem in AURA is designed around the following strict priorities (ordered by precedence):
1. **Privacy & Safety Invariants:** Non-negotiable hardware isolation, permission boundaries, and visible confirmation gates.
2. **Correctness:** Deterministic, validated behavior over probabilistic guessing.
3. **Voice Responsiveness:** Low-latency acoustic processing, streaming transcription, and rapid barge-in interruptibility.
4. **Stability:** Process isolation for heavy ML runtimes to ensure GUI responsiveness and crash immunity.
5. **Clear Lifecycle Management:** Deterministic start, lock/sleep handling, clean exit, and zero orphaned processes.
6. **Modularity:** Loose coupling via strictly typed interfaces and normalized adapters.
7. **Replaceable AI Models:** Pluggable model checkpoints and cloud adapters within locked engine wrappers.
8. **Testability:** High seam coverage across unit, integration, and manual hardware boundaries.
9. **Maintainability:** Standard library primitives, clear control flow, and no speculative abstractions.
10. **Resource Restraint:** Strict VRAM and RAM budgeting optimized for 6 GB-class laptop GPU hardware.

---

## 2. Target System & Locked Stack Baseline

* **Target OS:** Windows 11 (64-bit / x64, 22H2+)
* **Primary Runtime:** Python 3.12.x
* **Package & Dependency Manager:** `uv`
* **Desktop UI Engine:** PySide6 (Qt 6.8+ / QML / Qt Quick)
* **Audio Input / Output:** `sounddevice` (WASAPI Exclusive/Shared backend)
* **Audio Preprocessing:** `pywebrtc-audio` (AEC3, Noise Suppression, AGC)
* **Voice Activity Detection:** Silero VAD (ONNX Runtime)
* **Speech-to-Text (STT):** Primary: Google GenAI Cloud Audio Transcription (`gemini-3.7-flash`); Offline Fallback: `faster-whisper` (`large-v3-turbo` with CTranslate2)
* **Local LLM Engine:** `llama.cpp` / `llama-server` (standalone loopback service)
* **Text-to-Speech (TTS):** Qwen3-TTS (with Kokoro ONNX as lightweight fallback)
* **Data Validation & Schemas:** Pydantic v2
* **Desktop UI Automation:** `pywinauto` (Microsoft UI Automation backend) + `pywin32`
* **Browser Automation:** Playwright Python (Chromium async engine)
* **Screen Capture:** `mss`
* **Local Persistence:** SQLite 3 + SQLAlchemy 2.x + Alembic
* **Secrets Management:** Windows Credential Manager via `keyring`
* **Test Suite:** `pytest` + `pytest-qt` + `pytest-asyncio`

---

## 3. High-Level 5-Layer Component Model

AURA structures its architecture into five clean, decoupled layers designed for reliability, maintainability, and clear educational ownership:

```
 ┌────────────────────────────────────────────────────────────────────────────────────────┐
 │ 1. INPUT LAYER                                                                         │
 │    sounddevice (WASAPI 16kHz Mono) ──► Silero VAD / WebRTC                             │
 │    ──► In-Memory PCM16 WAV ──► Gemini Cloud Speech Transcription (gemini-3.7-flash)    │
 ├────────────────────────────────────────────────────────────────────────────────────────┤
 │ 2. INTELLIGENCE LAYER                                                                  │
 │    Gemini Cloud Brain (gemini-3.7-flash)                                               │
 │    * Conversational Reasoning & Intent Parsing   * Search Grounding / Web Synthesis    │
 │    * Clarifying Dialogue Formulation             * Structured Function / Tool Calling  │
 ├────────────────────────────────────────────────────────────────────────────────────────┤
 │ 3. TOOL & EXECUTION LAYER (Local)                                                      │
 │    Pydantic v2 Tool Registry ──► Windows Automation (pywinauto / pywin32)              │
 │    ──► Browser Control (Playwright async) ──► Filesystem & OS Operations               │
 ├────────────────────────────────────────────────────────────────────────────────────────┤
 │ 4. SAFETY & GOVERNANCE LAYER (Local)                                                   │
 │    * Authoritative State Engine (ACTIVE / INACTIVE / LISTENING / PROCESSING / ERROR)   │
 │    * Physical On-Screen Confirmation Modal Engine (Mandatory for Risky Actions)        │
 │    * Post-Action System Verification             * Global Emergency Stop Controller    │
 ├────────────────────────────────────────────────────────────────────────────────────────┤
 │ 5. PERSISTENCE & SECRETS LAYER (Local)                                                 │
 │    * Local Semantic Memory (SQLite + SQLAlchemy) * Windows Credential Manager (keyring)│
 │    * Local Action Audit Logging (Rotating Files) * Ephemeral Transcript UI State       │
 └────────────────────────────────────────────────────────────────────────────────────────┘
```

### Component Responsibility Matrix

| Layer / Component | Responsibility | Boundary & Constraints |
| :--- | :--- | :--- |
| **Input Layer (Voice & VAD)** | Audio capture via `sounddevice` (WASAPI), WebRTC AEC3/NS/AGC, and Silero VAD segmentation. | Hardware mic strictly closed when `INACTIVE`. Zero audio saved to disk. |
| **Input Layer (Cloud STT)** | Converts volatile float32 audio to 16kHz mono PCM16 WAV in RAM and transcribes via Gemini (`gemini-3.7-flash`). | In-memory only over TLS. Offline fallback to local Whisper is available if configured. |
| **Intelligence Layer (Gemini)** | Conversational reasoning, intent parsing, web search grounding, and structured function/tool selection. | Decoupled AI provider. Never executes arbitrary OS commands directly. |
| **QML UI** | Native Windows 11 visual interface. Renders assistant state, glow, confirmation modals, and latest ephemeral transcript. | Pure presentation layer. Never performs blocking I/O or direct DB/AI calls. |
| **Tool Registry** | Typed catalog of registered OS and system actions with Pydantic v2 validation schemas. | Strictly typed inputs/outputs, pre-execution gates, and post-action verifiers. |
| **Permission & Confirmer** | Enforces data separation and presents physical on-screen dialogs for sensitive/risky actions. | Blocks voice-only confirmation for dangerous operations. |
| **Windows Automation** | Interacts with native Windows desktop UI elements using `pywinauto` (UIA) and `pywin32`. | Operates in background threads with cancellation checkpoints. |
| **Browser Automation** | Drives headless/headed Chromium sessions using Playwright async API. | Task-scoped browser lifecycles; strict confirmation on commitment actions. |
| **Screen Access Manager** | Captures on-demand, task-scoped display frames using `mss`. | Frame buffers discarded immediately after inference; zero continuous recording. |
| **Memory & Persistence** | Manages session context (RAM) and structured long-term semantic facts (SQLite). | Validates and redacts data prior to storage. Excludes transcripts/raw audio. |
| **Secrets Manager** | Integrates with Windows Credential Manager via `keyring`. | Secure credential storage; zero plaintext secrets in files or logs. |
| **Emergency Stop Controller** | Global kill-switch orchestrator. Immediately halts automation, drops hooks, and cancels tasks. | Highest-priority interrupt across all worker queues and automation loops. |

---

## 4. Main Process & Threading Model

### 4.1 Process Ownership
The Main AURA Process (`aura-core`) hosts:
1. The PySide6 `QApplication` event loop.
2. The QML rendering engine and native desktop windowing.
3. The authoritative state machine.
4. The Tool Registry, Permission Engine, and Confirmation Engine.
5. The Worker Supervisor and Resource Coordinator.
6. The background `asyncio` loop running on dedicated worker threads.

### 4.2 UI Thread Responsiveness Invariant
The GUI / main thread is dedicated exclusively to rendering, animation handling, user input events, and state representation.

```
 ┌─────────────────────────────────────────────────────────────┐
 │                         MAIN THREAD                         │
 │  * Qt Event Loop & QML Scene Graph                          │
 │  * Visual State Animations & Window Controls                │
 │  * Physical On-Screen Confirmation Clicks                   │
 └──────────────────────────────┬──────────────────────────────┘
                                │ Non-blocking Signals/Slots
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │                   ASYNC WORKER THREAD POOL                  │
 │  * Subsystem Orchestration & Routing                        │
 │  * IPC Message Dispatch to Subprocesses                     │
 │  * File / Database Queries (SQLAlchemy)                     │
 │  * UI Automation Calls (pywinauto / pywin32)                │
 │  * Browser Automation Coroutines (Playwright)               │
 └─────────────────────────────────────────────────────────────┘
```

**Prohibited on GUI Thread:**
* Direct ML model inference or weight loading.
* Blocking filesystem scans or large I/O.
* Network HTTP requests or cloud API calls.
* UI Automation element searches or sleep loops.
* SQLite transaction execution.
* Audio stream capture or VAD inference.

---

## 5. Authoritative State Model

### 5.1 Public State Machine
AURA enforces a single authoritative state machine. The QML UI observes and mirrors this state but cannot independently transition itself.

```mermaid
stateDiagram-v2
    [*] --> INACTIVE
    
    INACTIVE --> LISTENING : Voice Toggle / Hotkey Pressed
    
    LISTENING --> PROCESSING : Speech Finalized (VAD Silence)
    LISTENING --> INACTIVE : Cancel / Timeout / Deactivate
    
    PROCESSING --> EXECUTING : Tool Selected
    PROCESSING --> SPEAKING : Direct Spoken Answer
    PROCESSING --> ERROR : Routing / Inference Failure
    PROCESSING --> LISTENING : Task Cancelled (Emergency Stop)
    PROCESSING --> INACTIVE : Explicit Deactivate / Lock / Sleep
    
    EXECUTING --> SPEAKING : Execution Verified & Answer Ready
    EXECUTING --> ERROR : Execution / Verification Failed
    EXECUTING --> LISTENING : Task Cancelled (Emergency Stop)
    EXECUTING --> INACTIVE : Explicit Deactivate / Lock / Sleep
    
    SPEAKING --> LISTENING : Barge-in Detected / Emergency Stop
    SPEAKING --> LISTENING : Speech Finished (Session Active)
    SPEAKING --> INACTIVE : Speech Finished / Deactivate / Lock / Sleep
    
    ERROR --> LISTENING : Error Handled (Session Active)
    ERROR --> INACTIVE : Error Rendered / Deactivate / Lock / Sleep
    
    INACTIVE --> INACTIVE : Windows Lock / Sleep
    LISTENING --> INACTIVE : Windows Lock / Sleep
    PROCESSING --> INACTIVE : Windows Lock / Sleep
    EXECUTING --> INACTIVE : Windows Lock / Sleep
    SPEAKING --> INACTIVE : Windows Lock / Sleep
    ERROR --> INACTIVE : Windows Lock / Sleep
```

### 5.2 Transition & Invariant Rules
1. **Microphone Isolation:** When transitioning into `INACTIVE` (from any state), the audio capture device is logically and physically disconnected.
2. **Deterministic Triggering:** State changes are initiated exclusively through typed internal event messages sent to the central state engine.
3. **Emergency Stop Scope:** Emergency Stop cancels current automation, tasks, and speech playback immediately, returning AURA to a safe idle/listening-ready state if master activation remains active. It does not force master `INACTIVE` unless accompanied by explicit deactivation, Windows lock, sleep, or application exit.
4. **Lock & Sleep Safety:** Windows workstation lock and sleep events trigger an instantaneous transition to `INACTIVE`. Upon unlock or system resume, AURA **must remain INACTIVE** until the user explicitly reactivates it.
5. **No Invalid Transitions:** Direct jumps such as `INACTIVE → EXECUTING` or `LISTENING → SPEAKING` are rejected by the state engine as illegal transitions and logged as integrity errors.

---

## 6. Voice Pipeline Architecture

### 6.1 Inbound Audio Processing Chain
The audio capture pipeline is designed for minimal latency, acoustic noise suppression, and absolute hardware privacy:

```
 [Windows Audio Endpoint]
           │ WASAPI Shared/Exclusive (16kHz, 16-bit Mono PCM)
           ▼
   [sounddevice Stream]
           │ Raw PCM Chunks (10ms / 20ms frames)
           ▼
 ┌─────────────────────────────────────────────────────────────┐
 │               WebRTC Audio Processing Layer                 │
 │  * Acoustic Echo Cancellation (AEC3 with Render Reference)  │
 │  * Noise Suppression (Stationary & Non-Stationary Noise)    │
 │  * Automatic Gain Control (AGC)                             │
 └──────────────────────────────┬──────────────────────────────┘
                                │ Clean Preprocessed Audio
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │                Silero VAD (ONNX Runtime)                    │
 │  * Frame-by-frame speech probability calculation            │
 │  * Start-of-Speech trigger (pre-roll buffer attachment)     │
 │  * End-of-Speech silence window detection (~400-600ms)      │
 └──────────────────────────────┬──────────────────────────────┘
                                │ Synchronized Utterance Audio Buffer (RAM)
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │         Primary Cloud STT (Gemini gemini-3.7-flash)         │
 │  * In-memory 16kHz Mono 16-bit PCM WAV encoding             │
 │  * Inline Google GenAI SDK transmission over TLS            │
 │  * Ephemeral transcript generation                          │
 └─────────────────────────────────────────────────────────────┘
                                │ (Offline Fallback Option)
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │         Local STT Worker (faster-whisper large-v3)          │
 │  * Optional offline fallback; not loaded in normal startup  │
 └─────────────────────────────────────────────────────────────┘
```

### 6.2 Acoustic Echo Cancellation & Barge-in Support
* **Render / Playback Reference:** The audio output subsystem provides the appropriate far-end/render playback reference directly to the WebRTC AEC3 module for echo cancellation, without requiring external OS loopback recording.
* **Barge-in Interruption:** While AURA is in the `SPEAKING` state, speech detection remains active. If new user speech is detected:
  1. A `BARGE_IN_TRIGGERED` event is immediately dispatched to AURA Core.
  2. AURA Core signals the TTS Worker and audio output subsystem to cancel active playback.
  3. Active speech playback is halted, giving priority to the user's new utterance.
  4. The state transitions from `SPEAKING` to `LISTENING`.
  5. Audio buffering captures the user's interrupting command. Interruption latency and cancellation responsiveness will be measured and tuned empirically during implementation.

---

## 7. Audio Output & Speech Synthesis

### 7.1 Outbound Audio Path
```
 [AURA Core / AI Response]
           │ Text String Response
           ▼
 ┌─────────────────────────────────────────────────────────────┐
 │                     TTS Worker Process                      │
 │  * Qwen3-TTS / Kokoro ONNX Synthesis Engine                 │
 │  * Streaming PCM Audio Chunk Generator                      │
 └──────────────────────────────┬──────────────────────────────┘
                                │ Streaming 24kHz / 16kHz PCM Chunks
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │                 Audio Output Stream Manager                 │
 │  * Sounddevice Output Stream (WASAPI)                       │
 │  * Real-time Playback Buffer Management                     │
 │  * Playback Reference Dispatch to WebRTC AEC3               │
 └──────────────────────────────┬──────────────────────────────┘
                                ▼
                       [Physical Speakers]
```

### 7.2 Playback Cancellation & Flush
The audio output manager maintains a non-blocking playback queue. When an interrupt or Emergency Stop is triggered, the playback queue is purged immediately, active output is stopped, and the audio stream transitions to idle. Actual cancellation latency will be measured and tuned on target hardware.

---

## 8. Process & Service Separation Boundaries

To safeguard application stability and satisfy strict memory isolation, heavy compute tasks are partitioned across isolated OS processes:

```
 ┌──────────────────────────────────────────────────────────────────┐
 │                     MAIN APPLICATION PROCESS                     │
 │  aura.exe (Python 3.12, PySide6 / QML, Core Orchestration)       │
 └─────────────┬─────────────────┬────────────────────┬─────────────┘
               │ Local IPC Pipe  │ Local IPC Pipe     │ Loopback HTTP
               ▼                 ▼                    ▼
     ┌──────────────────┐ ┌──────────────┐ ┌────────────────────┐
     │    STT WORKER    │ │  TTS WORKER  │ │    LLAMA-SERVER    │
     │  faster-whisper  │ │  Qwen3-TTS   │ │  llama.cpp binary  │
     │  (CTranslate2)   │ │ (ONNX/Torch) │ │ (127.0.0.1:28712)  │
     └──────────────────┘ └──────────────┘ └────────────────────┘
```

### Process Isolation Rationale
1. **AURA Core (`aura.exe`):** Lightweight UI and orchestration process. Crash-resilient; unaffected by native C++ segmentation faults in ML libraries.
2. **STT Worker Subprocess:** Manages `faster-whisper` and CTranslate2 runtimes. Can be restarted independently if an audio driver or inference thread crashes.
3. **TTS Worker Subprocess:** Encapsulates voice synthesis. Isolated memory space prevents Python GIL contention with UI event handling.
4. **Local LLM (`llama-server`):** Pre-compiled standalone C++ executable. Runs as an isolated child service bound strictly to localhost (`127.0.0.1`). Bypasses Python runtime overhead for large tensor operations.

---

## 9. Internal Communication & Data Contracts

### 9.1 Inter-Process Communication (IPC)
* **Python Subprocesses (STT / TTS):** Communicates with AURA Core via standard bidirectional multiprocessing `Pipe` / `Queue` abstractions utilizing standard Python serialization over volatile shared memory.
* **Local LLM (`llama-server`):** Communicates via standardized loopback HTTP REST API endpoints (`http://127.0.0.1:<port>/v1/chat/completions`) using `httpx` async client.

### 9.2 Normalized Message Envelope
All internal worker messages follow a standardized structural envelope:

```python
# Conceptual Envelope Structure
{
    "version": "1.0",
    "message_id": "msg_01J8F2A...",
    "correlation_id": "req_01J8F29...",
    "timestamp": 1724345600.123,
    "message_type": "COMMAND | RESULT | EVENT | ERROR | HEARTBEAT",
    "sender": "aura_core | stt_worker | tts_worker",
    "recipient": "stt_worker | tts_worker | aura_core",
    "payload": { ... },
    "error": None
}
```

### 9.3 In-Memory Volatile Audio Transfer
* Audio frames and temporary PCM arrays are transferred exclusively through volatile in-memory buffers.
* Raw voice audio is **never written to disk**, temporary files (`/tmp`, `.wav`), or persistent databases.

---

## 10. Worker Supervision & Resiliency

### 10.1 Supervisor Lifecycle Engine
The `WorkerSupervisor` in AURA Core manages child process lifecycles:
1. **Startup Coordination:** Spawns `llama-server`, STT Worker, and TTS Worker during application initialization; verifies TCP and IPC readiness via heartbeat handshakes.
2. **Health Monitoring:** Periodic non-blocking health checks every 2 seconds.
3. **Crash Detection & Controlled Restart:** If a worker crashes:
   * AURA Core transitions the affected subsystem to an unavailable state.
   * Logs a high-priority diagnostic event.
   * Attempts a throttled restart (max 3 attempts in 60 seconds).
   * **No Silent Fallbacks:** If a local worker fails, AURA **never silently routes data to cloud providers** without explicit notification and approval.
4. **Clean Teardown:** On application exit or Windows shutdown, the supervisor sends `SIGTERM`, waits up to 1500ms for graceful release of resources, and issues `SIGKILL` if necessary to prevent orphaned processes.

---

## 11. GPU & Resource Coordination

### 11.1 Hardware Adaptation & Resource Principles
The target hardware features an NVIDIA GeForce RTX 3050 Laptop GPU (6 GB VRAM). Rather than relying on unverified static allocation assumptions, the architecture enforces the following operational principles:
* **Runtime Resource Measurement:** Query actual free and used VRAM and system memory dynamically at runtime where technically supported by the OS and driver interfaces.
* **Empirical Benchmarking:** All candidate model sizes, quantization profiles, and runtime parameters must be benchmarked directly on target hardware under realistic system loads.
* **Residency Management:** The `ResourceCoordinator` actively prevents uncontrolled simultaneous residency of heavy models that could exceed hardware limits or destabilize real-time audio tasks.
* **Configurable Safety Margins:** Memory reservations and scheduling thresholds use configurable, runtime-tested safety margins rather than rigid, unmeasured constants.
* **No Silent CPU Fallback:** If GPU acceleration or memory allocation fails, AURA must never silently degrade execution to CPU without explicit diagnostic logging and user-transparent reporting.

### 11.2 Resource Coordinator Policy
The `ResourceCoordinator` coordinates model residency and inference sequencing based on observed resource behavior:
* **Execution Priority Hierarchy:**
  1. Real-time microphone audio processing and speech detection (highest priority).
  2. Spoken barge-in interruptibility.
  3. Speech-to-text (STT) transcription.
  4. User-facing text-to-speech (TTS) synthesis.
  5. Local LLM text generation.
  6. Background and batch automation tasks (lowest priority).
* **Concurrency Management:** Serializes or coordinates heavy GPU-bound inference steps when measured VRAM headroom indicates potential contention.
* **Adaptive Pressure Handling:** Adjusts scheduling and reports resource warnings when system memory pressure is detected.

---

## 12. Intelligence & Decision Pipeline

The `IntelligenceRouter` inspects user utterances and selects the most efficient, safe execution path:

```mermaid
flowchart TD
    A[Finalized Spoken Utterance] --> B{Deterministic Fast-Path?}
    B -- Unambiguous Command (e.g. Mute, Open App) --> C[Execute Local Tool Directly]
    B -- Conversational / Complex / Needs Reasoning --> D[Gemini Cloud Brain gemini-3.7-flash]
    
    D -- Direct Answer / Explanation --> E[Synthesize Response & Speak]
    D -- Web Information Needed --> F[Gemini Search Grounding ──► Answer]
    D -- System / Browser / OS Action Needed --> G[Generate Structured Function Call]
    
    G --> H[Pydantic Tool Validation]
    H --> I{Requires Confirmation?}
    I -- Risky Action --> J[Show On-Screen Confirmation Modal]
    J -- Approved --> K[Execute Local Tool & Verify]
    J -- Denied / Cancelled --> L[Abort Action & Report]
    I -- Safe Action --> K
    K --> M[Report Outcome & Synthesize Audio]
```

### Intelligence Principles
1. **Pragmatic Technology Selection:** Use the best, simplest, most reliable technology for each job. Gemini cloud models serve as the primary conversational and reasoning intelligence.
2. **Tool-First Security:** The cloud AI model never executes OS commands directly; all actions are mediated through typed local Pydantic tools.
3. **Deterministic Fast-Path:** Simple, unambiguous system operations bypass model generation entirely for instant execution.
4. **Search Grounding:** Web-search queries leverage Gemini's native search grounding rather than complex, brittle custom search scrapers.
5. **Offline Fallback:** Local tool execution remains operational offline; optional local models can be engaged if configured.

---

## 13. AI Provider Abstractions

AURA Core defines normalized provider interfaces to ensure pluggability:

```python
# Conceptual Abstract Boundaries
class SpeechRecognizer(Protocol):
    async def transcribe(self, audio_data: bytes) -> TranscriptionResult: ...

class SpeechSynthesizer(Protocol):
    async def synthesize_stream(self, text: str) -> AsyncIterator[bytes]: ...

class LLMProvider(Protocol):
    async def generate_response(self, prompt: PromptContext) -> ModelResponse: ...
    async def generate_tool_call(self, prompt: PromptContext, tools: list[ToolDefinition]) -> ToolCallResponse: ...
```

All provider adapters (`FasterWhisperAdapter`, `LlamaServerAdapter`, `GeminiCloudAdapter`, `OpenAICloudAdapter`, `QwenTTSAdapter`) implement these contracts and return normalized AURA data objects.

---

## 14. Tool Registry & Execution Pipeline

All computer control and system interactions execute through typed tools defined via Pydantic v2:

```
 [User Utterance] ──► [Router] ──► [Select Tool & Parse Arguments]
                                               │
                                               ▼
                                 [Pydantic v2 Schema Validation]
                                               │
                                               ▼
                                   [Permission Engine Gate]
                                               │
                                               ▼
                                 [Confirmation Engine Gate]
                                   (On-Screen Dialog if Risky)
                                               │
                                               ▼
                                   [Execute Tool Action]
                                               │
                                               ▼
                                  [Post-Action Verification]
                                               │
                                               ▼
                                 [Append to Action Audit Log]
                                               │
                                               ▼
                                    [Return Typed Result]
```

### Tool Specification Attributes
Every tool registered in the `ToolRegistry` declares:
* `name`: Unique alphanumeric identifier (e.g., `windows_launch_app`).
* `description`: Exact technical description of what the tool accomplishes.
* `input_schema`: Pydantic v2 model enforcing argument types and constraints.
* `risk_level`: `ROUTINE` (autonomous execution) or `RISKY` (mandatory on-screen confirmation).
* `required_permissions`: Exact permissions needed (`FILE_READ`, `PROCESS_SPAWN`, `NETWORK_TRANSMIT`, etc.).
* `lock_restricted`: Boolean indicating whether execution is strictly blocked while Windows is locked.
* `cancellable`: Boolean indicating whether the tool respects cooperative cancellation tokens.
* `verifier`: Dedicated verification callable to confirm post-execution outcome.

---

## 15. Risk & Permission Engine

### 15.1 Separation of Permission Boundaries
The `PermissionEngine` enforces strict separation between four distinct security tiers:
1. **Permission to Access (Observe):** Reading local files, inspecting UI elements, taking a temporary screenshot.
2. **Permission to Process (Reason):** Parsing captured text, evaluating ASTs, running local model inference.
3. **Permission to Transmit (Network):** Sending telemetry or queries to external cloud AI endpoints.
4. **Permission to Act (Execute):** Modifying files, launching processes, sending emails, deleting data.

*Invariant:* Authorization for Tier 1 never grants implicit authorization for Tier 3 or Tier 4.

### 15.2 Mandatory Confirmation Classification

| Risk Level | Action Types | Authorization Policy |
| :--- | :--- | :--- |
| **Routine (Autonomous)** | Window minimization, volume change, app launching, local file reading, web search navigation, temporary screenshot capture. | Autonomous execution after tool argument validation. |
| **Risky (Mandatory Confirmation)** | File/folder deletion, file overwrite, system shutdown/reboot, terminal/PowerShell execution, sending emails/messages, financial transactions, form submission with credentials. | **Physical on-screen button click required.** Spoken confirmation strictly rejected. |

---

## 16. Confirmation Engine

```
 [Risky Action Identified]
            │
            ▼
 ┌─────────────────────────────────────────────────────────────┐
 │                Confirmation Engine (Core)                   │
 │  * Generates unique Confirmation Token                      │
 │  * Binds token to exact action, parameters, and target      │
 │  * Sets 30-second expiration timer                          │
 └──────────────────────────────┬──────────────────────────────┘
                                │ Qt Signal
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │               Physical On-Screen Modal (QML)                │
 │  * Displays exact action and impacted target path           │
 │  * Explains consequences clearly in plain language          │
 │  * Renders physical [Approve] and [Cancel] buttons          │
 └──────────────────────────────┬──────────────────────────────┘
                                │ User Physical Mouse Click
                                ▼
 ┌─────────────────────────────────────────────────────────────┐
 │                     Validation Check                        │
 │  * Verifies Token Match, Unexpired, and Windows Unlocked    │
 │  * Voice "Yes" is strictly ignored / rejected               │
 └─────────────────────────────────────────────────────────────┘
```

### 16.1 Physical Authorization Channel & Risk Mitigation
The Confirmation Engine prevents voice-only authorization of protected, irreversible, or destructive actions by enforcing an independent physical UI authorization channel. This architecture mitigates accidental or ambient spoken approval and ensures that high-impact operations require explicit user interaction before execution.

---

## 17. Emergency Stop Controller

### 17.1 Global Cancellation Architecture
The `EmergencyStopController` acts as a top-priority asynchronous cancellation broadcast mechanism that decouples task-level cancellation from master application lifecycle:

```
 [Spoken "STOP" / "HALT"] OR [Global Hotkey: Win+Shift+Esc]
                           │
                           ▼
 ┌─────────────────────────────────────────────────────────────┐
 │                  Emergency Stop Controller                  │
 └─────────────┬───────────────────┬───────────────────┬───────┘
               │ Cancel Signal     │ Cancel Signal     │ Cancel Signal
               ▼                   ▼                   ▼
     ┌───────────────────┐ ┌───────────────┐ ┌─────────────────┐
     │ Task Manager      │ │ Audio / TTS   │ │ Automation Hook │
     │ * Abort workflows │ │ * Stop TTS    │ │ * Release mouse │
     │ * Cancel tools    │ │ * Clear queue │ │ * Release keys  │
     │ * Drop confirms   │ │               │ │                 │
     └───────────────────┘ └───────────────┘ └─────────────────┘
```

### 17.2 Separation of Master Activation from Task Execution
* **Task Cancellation Scope:** When Emergency Stop fires:
  1. Immediately halts active task execution and background automation.
  2. Cancels active TTS speech playback.
  3. Releases all mouse and keyboard hooks or injected inputs.
  4. Cancels pending on-screen confirmation requests associated with the stopped task.
  5. Prevents any subsequent queued steps in the task from executing.
  6. Propagates cancellation tokens across all relevant worker processes.
  7. Returns execution to a safe idle or listening-ready condition.
* **Master Lifecycle Separation:** If AURA was explicitly active and no deactivation, Windows lock, or sleep event occurred, Emergency Stop leaves AURA in its active/listening-ready state without tearing down master activation. Master `INACTIVE` state remains strictly reserved for explicit user deactivation, workstation lock, system sleep, or application exit.

---

## 18. Task Manager & Workflow Engine

### 18.1 Multi-Step Task Execution
The `TaskManager` coordinates multi-step tasks and asynchronous workflows:
* **Task State Tracking:** Every task possesses a unique `task_id`, `state` (`PENDING`, `RUNNING`, `PAUSED_FOR_CONFIRMATION`, `CANCELLED`, `COMPLETED`, `FAILED`), and execution timeline.
* **One-Shot Reminders & Timers:** Supported using Python `asyncio` timers scheduled in memory.
* **Exclusion of V1 Recurring Cron:** Periodic background cron automation is explicitly excluded from V1.

---

## 19. Windows Automation Layer

### 19.1 Layered Automation Strategy
```
 ┌─────────────────────────────────────────────────────────────┐
 │                Primary: Microsoft UI Automation             │
 │         pywinauto (UIA Backend) - Semantic Accessibility    │
 ├─────────────────────────────────────────────────────────────┤
 │                Secondary: Native Windows APIs               │
 │         pywin32 / Ctypes - Window Messages, Window Handles  │
 ├─────────────────────────────────────────────────────────────┤
 │                Fallback: Virtual Input Injection            │
 │         pywinauto / SendInput - Coordinate Click / Keystroke│
 └─────────────────────────────────────────────────────────────┘
```

### 19.2 Automation Safeguards
* **Semantic Control Preferred:** AURA always attempts to identify controls via UI Automation properties (AutomationId, Name, ClassName) before resorting to raw coordinate clicks.
* **Pre-Action State Inspection:** Ensures the target application window is active, focused, and not occluded before injecting input.

---

## 20. Browser Automation Architecture

### 20.1 Playwright Integration
* **Engine:** Playwright Python async API driving Chromium.
* **Lifecycle:** Browser processes are launched **on-demand** when a browser task starts and cleanly closed upon task completion. No continuous background browser instances are kept alive.
* **DOM Security:** AI models cannot execute unconstrained arbitrary JavaScript strings in the browser. Browser interactions occur strictly through typed registered tools (`browser_navigate`, `browser_click_element`, `browser_fill_input`, `browser_extract_text`).
* **Commitment Gate:** Final form submissions, financial transactions, or account-impacting actions trigger mandatory on-screen confirmation before the submit event is dispatched.

---

## 21. Screen Access Manager

### 21.1 Task-Scoped Visual Awareness
* **On-Demand Only:** Visual screen capture is triggered exclusively when the user issues an explicit spoken command (e.g., *"Look at this screen and explain the chart"*).
* **Capture Technology:** `mss` multi-monitor screen grabber.
* **Lifecycle:** Captured frames reside strictly in volatile memory during visual reasoning and are **purged immediately** after inference. Continuous frame grabbing and passive surveillance are strictly prohibited.
* **Cloud Transmission Control:** If visual inference requires cloud vision models, the Screen Access Manager prompts for explicit transmission authorization before dispatching the image.

---

## 22. Memory Architecture

```
 ┌─────────────────────────────────────────────────────────────┐
 │                   SESSION CONTEXT (RAM ONLY)                │
 │  * Volatile short-term working memory                       │
 │  * Active dialog history & intermediate tool outputs        │
 │  * Completely discarded on application exit or reset        │
 └─────────────────────────────────────────────────────────────┘
                               ▲
                               │ Extracted Semantic Facts
                               ▼
 ┌─────────────────────────────────────────────────────────────┐
 │               LONG-TERM MEMORY (LOCAL SQLITE)               │
 │  * Structured semantic facts (key-value / predicate records)│
 │  * Explicit user preferences and custom configurations      │
 │  * Fully inspectable, editable, and purgable via UI         │
 └─────────────────────────────────────────────────────────────┘
```

### Memory Rules & Secret Redaction
* **Prohibited in Memory:** Raw audio streams, verbatim conversation transcripts, passwords, OTPs, authentication tokens, API keys, and payment credentials are strictly excluded.
* **Extraction Sanitization:** The Memory Manager filters all facts through regex and entropy-based credential detectors before writing to SQLite.

---

## 23. Database & Persistence Layer

* **Database Engine:** SQLite 3 (WAL mode enabled for concurrent read performance).
* **ORM & Query Layer:** SQLAlchemy 2.x (async session mapping).
* **Schema Evolution:** Alembic database migration scripts.
* **Data Domains:**
  1. `structured_memories`: Semantic user preferences and facts.
  2. `application_settings`: Non-secret desktop preferences.
  3. `action_audit_log`: Append-only security and tool execution history.
  4. `schema_metadata`: Versioning and migration state.

---

## 24. Secrets & Key Management

* **Storage Technology:** Windows Credential Manager accessed via the `keyring` library.
* **Isolation Invariant:** API keys, cloud tokens, and credentials are never stored in SQLite, plain JSON files, environment variables, or application logs.
* **Memory Handling:** In-memory secrets are held only during active network requests and wiped immediately thereafter.

---

## 25. Audit & Technical Logging

### 25.1 Technical Diagnostic Logs
* **Purpose:** System debugging, error tracing, performance profiling.
* **Format:** Python `logging` with `RotatingFileHandler` (max 5 MB per file, 3 backups).
* **Location:** `%LOCALAPPDATA%\AURA\logs\aura_diagnostics.log`.
* **Sanitization:** Strict automatic redaction of API keys, tokens, and personal credentials.

### 25.2 Action Audit Log
* **Purpose:** User-facing security audit trail of all actions executed by AURA.
* **Storage:** Dedicated SQLite `action_audit_log` table.
* **Attributes:** Timestamp, Tool Name, Target Path/Resource, Status, Confirmation Token (if applicable), Verification Result.
* **Exclusions:** Zero conversation transcripts or voice recordings are logged.

---

## 26. Error Model & Fault Normalization

### 26.1 Standard Error Categories
All internal exceptions are caught and normalized into typed domain errors:
* `ValidationError`: Malformed tool inputs or schema violations.
* `PermissionDeniedError`: Operation refused by the Permission Engine.
* `ConfirmationDeclinedError`: User declined or confirmation expired.
* `WorkerUnavailableError`: STT, TTS, or LLM subprocess not responding.
* `ToolExecutionError`: Low-level tool failure during execution.
* `VerificationFailedError`: Post-action state check failed.
* `CancellationError`: Operation halted by user or Emergency Stop.
* `LockRestrictedError`: Action blocked due to Windows lock state.

### 26.2 User-Facing Error Protection
Raw Python stack traces and internal C++ error codes are never spoken or rendered directly to the user. The UI receives friendly, safe, plain-language summaries while technical logs retain diagnostic details.

---

## 27. Action Verification Framework

* **Verification as a Mandatory Stage:** Every tool execution must perform a post-action check before reporting success.
* **Deterministic Verification Mechanisms:**
  * *App Launch:* Verify window handle or process ID exists.
  * *File Move / Copy:* Verify file existence and byte size at destination.
  * *File Delete:* Verify target path no longer exists on filesystem.
  * *Volume / System Change:* Query Windows audio endpoint for resulting level.
  * *Browser Navigation:* Verify active page URL and DOM readiness.
* **Honest Failure Reporting:** If verification fails or is uncertain, AURA explicitly reports the uncertainty rather than claiming success.

---

## 28. Workstation Lock, Sleep & Lifecycle

### 28.1 Windows Event Handling
AURA monitors Windows session change notifications via `pywin32` (`WM_WTSSESSION_CHANGE`):
1. **On `WTS_SESSION_LOCK` / System Sleep:**
   * Microphone hardware immediately closed and audio streams severed.
   * State engine transitions immediately to `INACTIVE`.
   * Active tool automation and pending confirmation dialogs are paused/cancelled.
2. **On `WTS_SESSION_UNLOCK` / System Resume:**
   * AURA **remains INACTIVE**.
   * Microphone remains unhooked until the user explicitly triggers activation via hotkey or UI.

---

## 29. Startup, System Tray & Window Lifecycle

* **Windows Startup:** Optional user setting (managed via Windows Startup Registry key pointing to `aura.exe --autostart`).
* **Auto-start State:** Always begins in the `INACTIVE` state.
* **System Tray Implementation:** Minimal `QSystemTrayIcon`. Contains exactly one menu item: **`Open AURA`**.
* **Window Close Behavior:** Clicking the title bar `X` button triggers a **full application exit** (`QApplication::quit()`). All worker processes, `llama-server`, threads, and audio streams are terminated cleanly.

---

## 30. Storage & Configuration Layout

```
 %LOCALAPPDATA%\AURA\
 ├── config\
 │   └── settings.json           <-- Non-sensitive user settings
 ├── data\
 │   └── aura.db                 <-- SQLite database (Memories & Audit Logs)
 ├── logs\
 │   ├── aura_diagnostics.log    <-- Technical rotating log
 │   └── llama_server.log        <-- Local LLM runtime diagnostics
 └── models\                     <-- Local model checkpoints (Configurable)
     ├── stt\                    <-- faster-whisper checkpoints
     ├── llm\                    <-- llama.cpp GGUF weights
     └── tts\                    <-- Qwen3-TTS / Kokoro weights
```

---

## 31. End-to-End Event & Data Flows

### Flow 1: Simple System Command (Direct Tool)
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Mic as Voice Pipeline
    participant STT as STT Worker
    participant Router as Intelligence Router
    participant Core as AURA Core
    participant Tool as Tool Registry
    participant Verifier as Action Verifier
    participant TTS as TTS Worker

    User->>Mic: Spoken command ("Mute volume")
    Mic->>STT: Clean PCM frames
    STT->>Router: "Mute volume"
    Router->>Tool: Match tool: windows_set_volume(level=0)
    Tool->>Core: Validate schema & permissions (ROUTINE)
    Core->>Tool: Execute action
    Tool->>Verifier: Inspect endpoint mute state
    Verifier-->>Core: Verified (Volume = 0%)
    Core->>TTS: "Volume is muted."
    TTS-->>User: Spoken audio output
```

### Flow 2: General Knowledge Question (Local / Cloud LLM)
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Mic as Voice Pipeline
    participant STT as STT Worker
    participant Router as Intelligence Router
    participant LLM as Local/Cloud LLM
    participant TTS as TTS Worker

    User->>Mic: Spoken question ("What is quantum computing?")
    Mic->>STT: Audio stream
    STT->>Router: Transcription text
    Router->>LLM: Generate response
    LLM-->>Router: Concise plain-text answer
    Router->>TTS: Streaming text chunks
    TTS-->>User: Spoken voice synthesis
```

### Flow 3: Risky Action with Visible Confirmation
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Router as Intelligence Router
    participant Confirmer as Confirmation Engine
    participant UI as QML Modal Dialog
    participant Tool as File System Tool
    participant Audit as Action Audit Log

    User->>Router: "Delete the temporary build folder"
    Router->>Confirmer: Request approval (RISKY: delete_folder)
    Confirmer->>UI: Show on-screen confirmation modal
    Note over UI,User: Spoken "Yes" is ignored.
    User->>UI: Physical Click: [Approve]
    UI->>Confirmer: Token validated
    Confirmer->>Tool: Execute deletion
    Tool->>Audit: Record deletion event in SQLite
    Tool-->>User: "Folder deleted successfully."
```

### Flow 4: Screen-Aware Question (On-Demand)
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Screen as Screen Access Manager
    participant VLM as Vision Model Adapter
    participant TTS as TTS Worker

    User->>Screen: "Look at this error on my screen"
    Screen->>Screen: mss grab active screen frame (RAM)
    Screen->>VLM: Send frame buffer + prompt
    VLM-->>Screen: Structured explanation
    Screen->>Screen: Discard and purge frame from RAM
    Screen->>TTS: "The error indicates a syntax error on line 42."
    TTS-->>User: Spoken voice output
```

### Flow 5: Spoken Barge-in Interruption
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Out as Audio Output
    participant VAD as Silero VAD
    participant Core as AURA Core
    participant TTS as TTS Worker

    TTS->>Out: Streaming speech output (Speaking...)
    User->>VAD: Spoken Interruption ("Stop, cancel that")
    VAD->>Core: BARGE_IN_TRIGGERED
    Core->>Out: Flush playback buffer immediately
    Core->>TTS: Cancel synthesis worker
    Core->>Core: Transition: SPEAKING -> LISTENING
    Note over Core,User: Audio playback cancelled; new utterance captured
```

### Flow 6: Emergency Stop
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Core as AURA Core
    participant Task as Task Manager
    participant Auto as Windows Automation
    participant TTS as Audio / TTS

    User->>Core: Win+Shift+Esc / Spoken "EMERGENCY STOP"
    Core->>Task: Abort all running tasks & pending confirmations
    Core->>Auto: Release mouse/keyboard hooks
    Core->>TTS: Flush playback & silence audio
    Core->>Core: Return to Safe Idle / Listening-Ready State
    Note over Core: Active automation halted immediately; master state preserved if active
```

---

## 32. Future Source Code Structure

```
c:\projects\AURA\
├── PRD.md
├── DESIGN.md
├── TECH_STACK.md
├── AGENTS.md
├── ARCHITECTURE.md
├── README.md
├── pyproject.toml
├── uv.lock
├── src\
│   └── aura\
│       ├── __init__.py
│       ├── app\                    <-- Application entry point & Qt app bootstrap
│       ├── core\                   <-- Authoritative state machine & event bus
│       ├── ui\                     <-- PySide6 QML controllers & view models
│       ├── voice\                  <-- sounddevice audio stream, WebRTC AEC, VAD
│       ├── ai\                     <-- Router, local LLM client, cloud adapters
│       ├── tools\                  <-- Tool registry & Pydantic v2 schemas
│       ├── automation\             <-- pywinauto & pywin32 desktop automation
│       ├── browser\                <-- Playwright async browser automation
│       ├── screen\                 <-- mss screen grabber & frame manager
│       ├── memory\                 <-- Memory manager & fact sanitizer
│       ├── persistence\            <-- SQLAlchemy models, SQLite & Alembic
│       ├── security\               <-- Permission Engine, Confirmer, Secrets
│       ├── tasks\                  <-- Task manager, timers, Emergency Stop
│       ├── platform\windows\       <-- Windows session, tray, hotkey bindings
│       └── observability\          <-- Audit logger & rotating technical logs
├── services\
│   ├── stt_worker\                 <-- faster-whisper standalone worker
│   └── tts_worker\                 <-- Qwen3-TTS / Kokoro standalone worker
└── tests\
    ├── unit\                       <-- State, schemas, tools, permission tests
    ├── integration\                <-- Subprocess IPC, DB, and adapter tests
    └── manual\                     <-- Hardware mic, AEC, and UX test checklists
```

---

## 33. Subsystem Dependency Boundaries

To maintain strict modularity and avoid circular coupling, architectural dependencies flow strictly inward:

```
 [QML UI Layer] ──► [Core Application Layer]
                            │
                            ▼
           [Domain Abstractions & Security Layer]
                            │
                            ▼
 ┌─────────────────────────────────────────────────────────────┐
 │                 Concrete Infrastructure                     │
 │  * Persistence (SQLite)        * Audio Pipeline (WASAPI)    │
 │  * Tool Implementations        * AI Providers (llama/Cloud) │
 │  * Windows Automation          * Browser Automation         │
 └─────────────────────────────────────────────────────────────┘
```

### Invariant Rules
1. **UI Decoupling:** QML and UI controllers must never import `sqlite3`, `sqlalchemy`, `playwright`, `pywinauto`, or direct ML libraries.
2. **Persistence Boundary:** Database sessions and SQL queries are confined exclusively to `src/aura/persistence/`.
3. **Core Independence:** Core business logic depends strictly on abstract provider protocols, not concrete vendor SDKs.

---

## 34. Testing & Verification Architecture

```
 ┌─────────────────────────────────────────────────────────────┐
 │                      1. UNIT TESTS                          │
 │  * State machine transitions and invalid transition guards   │
 │  * Pydantic v2 tool schema validations                      │
 │  * Permission Engine authorization rules                    │
 │  * Memory extraction and secret sanitization filters        │
 ├─────────────────────────────────────────────────────────────┤
 │                   2. INTEGRATION TESTS                      │
 │  * Subprocess IPC message serialization & roundtrip         │
 │  * SQLite schema migrations via Alembic                     │
 │  * llama-server loopback REST client contracts              │
 │  * Playwright browser session lifecycle                     │
 ├─────────────────────────────────────────────────────────────┤
 │               3. MANUAL HARDWARE / UX CHECKS                │
 │  * Physical microphone capture quality & noise suppression  │
 │  * Spoken barge-in interruption latency (< 200ms)           │
 │  * Real desktop UI Automation and mouse/keyboard release    │
 │  * Windows lock/sleep transition and tray lifecycle         │
 └─────────────────────────────────────────────────────────────┘
```

---

## 35. Implementation Stages & Roadmap

The V1 implementation roadmap is structured as:

* **Stage 1:** Project bootstrap, virtual environment, and pytest infrastructure. *(Complete)*
* **Stage 2:** Native PySide6 / QML window shell, authoritative state engine, and WASAPI audio capture with Silero VAD. *(Complete)*
* **Stage 3:** Primary Gemini cloud speech transcription (`gemini-3.7-flash`), Windows Credential Manager integration, and developer test CLIs. *(Complete)*
* **Stage 4:** Gemini Live real-time bidirectional audio streaming session (`gemini-3.1-flash-live-preview`) locked to `Aoede` voice with streaming playback and interruptibility. *(Complete)*
* **Stage 5:** Safe structured tool & function-calling framework (Pydantic v2 schemas, permission gates, visible confirmation modals, Emergency STOP). *(Complete)*
* **Stage 6:** Windows desktop automation (`open_application`, `focus_application`, `close_application`, `list_open_windows`, `get_active_window`, `type_text`, `press_key`), safe scoped filesystem tools (`find_files`, `get_file_info`, `open_file`, `reveal_in_file_explorer`, `create_folder`, `rename_file_or_folder`, `move_file_or_folder`), Playwright browser automation (`browser_open`, `browser_navigate`, `browser_search`, `browser_get_page_info`, `browser_click`, `browser_type`, `browser_press_enter`), and master audio volume controls (`get_volume`, `set_volume`, `mute_volume`). *(Complete)*
* **Stage 7:** Structured semantic fact memory (SQLite / SQLAlchemy), secret redaction, persistent audit logs, reminders service, and system settings. *(Complete)*
* **Stage 8:** End-to-end integration, single-instance mutex, session lock listener, frozen paths, and Windows packaging/installer (`aura.spec`, `installer.iss`). *(Complete)*
* **AURA V2:** Visible daily-work assistant (Specialist router with `LIVE`/`FAST`/`QUALITY`/`DEEP`, Chrome profile discovery & window reuse, Zero-OpenAI-API ChatGPT web workflow, Zero-Google-API Gmail web compose with mandatory physical confirmation gate). *(Complete)*

---

## 36. Architecture Decision Records (ADR)

| Decision | Selected Strategy | Rationale & Trade-offs | Status |
| :--- | :--- | :--- | :--- |
| **Pragmatic Technology Selection** | Use best, simplest, most reliable technology for each layer | Cloud STT/LLM simplifies architecture and increases reliability; local execution guarantees OS safety and control. | **Approved** |
| **Primary Speech Recognition** | Gemini Cloud Audio Transcription (`gemini-3.7-flash`) | Ultra-low latency, robust English/Hinglish multilingual recognition; zero local VRAM footprint during normal runtime. | **Approved** |
| **Primary Conversational AI** | Gemini Cloud Models with Function Calling & Grounding | High reasoning capability, native tool selection, built-in search grounding; eliminates local LLM server management in V1. | **Approved** |
| **Offline Fallback Architecture** | `faster-whisper` and `llama.cpp` as optional fallback candidates | Preserves future offline capabilities without forcing complex multi-model local GPU orchestration on primary V1 runtime. | **Approved** |
| **State Authority** | Single centralized State Engine in AURA Core | Prevents UI state drift; ensures deterministic, testable transitions. | **Approved** |
| **Tool Execution** | Strictly typed Pydantic v2 Tool Registry | Prevents direct unvalidated LLM code execution on the OS. | **Approved** |
| **Permission Model** | Centralized 4-tier Permission Engine | Guarantees absolute separation between access, reasoning, transmission, and action. | **Approved** |
| **Safety Confirmation** | Mandatory physical on-screen click for risky actions | Prevents voice-only authorization of protected actions and ambient spoofing. | **Approved** |
| **Barge-in Support** | WebRTC AEC3 reference feed + Silero VAD interrupt | Enables natural conversational interruptions during speech output. | **Approved** |
| **Memory Separation** | RAM-only Session Context + SQLite Structured Facts | Protects privacy; prohibits storing raw transcripts or voice audio. | **Approved** |
| **Secrets Store** | Windows Credential Manager via `keyring` | Native, secure Windows credential storage; no keys in plain files. | **Approved** |

---

## 37. Non-Goals of this Architecture

This architectural specification explicitly does **NOT**:
1. Support multi-user accounts, mobile companion apps, or IoT ecosystems.
2. Store raw audio recordings or verbatim conversation histories.
3. Permit silent routing or unconfirmed execution of destructive commands.
4. Require mandatory local GPU model loading for primary V1 runtime.

---

## 38. Specification Invariant Audit

| Invariant Requirement | Document | Verification Status in Architecture |
| :--- | :--- | :--- |
| **Master INACTIVE mic cutoff** | PRD.md / AGENTS.md | **Enforced:** Mic completely closed when `INACTIVE`. Zero background capture. |
| **No transcript / audio persistence** | PRD.md / AGENTS.md | **Enforced:** Raw audio and transcripts remain in volatile RAM only; never written to disk. |
| **Mandatory on-screen confirmation** | PRD.md / AGENTS.md | **Enforced:** Spoken "yes" rejected for risky actions; physical mouse click required. |
| **Emergency Stop reach** | PRD.md / AGENTS.md | **Enforced:** Broadcasts interrupt to all automation loops, workers, and audio queues. |
| **Locked stack compliance** | TECH_STACK.md | **Enforced:** Python 3.12, PySide6/QML, `sounddevice`, `google-genai`, Pydantic v2, `pywinauto`, SQLite. |
| **UI thread non-blocking guarantee** | AGENTS.md | **Enforced:** All cloud requests, I/O, DB, and automation tasks offloaded to worker threads. |
| **Zero OpenAI API Dependency** | PRD.md / AGENTS.md | **Enforced:** ChatGPT workflow drives visible Chrome browser tab typing; no OpenAI SDK. |
| **Zero Google Gmail API Dependency** | PRD.md / AGENTS.md | **Enforced:** Gmail workflow drives visible Chrome web compose; no Google Gmail SDK/OAuth. |
| **Permanent Aoede Voice Lock** | AGENTS.md / TECH_STACK.md | **Enforced:** Locked to Aoede on initial connect, reconnect, and deactivate/reactivate. |

---

## 39. AURA V2 Daily-Work Assistant Architecture

AURA V2 augments the voice-first desktop core with visible browser automation and deterministic multi-model routing:

```
                  ┌───────────────────────────────┐
                  │    User Voice Interaction     │
                  │   (Gemini Live: Flash 3.1)    │
                  │    Locked Voice: 'Aoede'      │
                  └──────────────┬────────────────┘
                                 │
                   Conversational Reasoning / Tools
                                 │
                                 ▼
                  ┌───────────────────────────────┐
                  │   Specialist Router (Gemini)  │
                  ├───────────────────────────────┤
                  │ LIVE:    Conversation & tools │
                  │ FAST:    gemini-2.5-flash     │
                  │ QUALITY: gemini-2.5-pro       │
                  │ DEEP:    gemini-2.5-pro + rsn │
                  └──────────────┬────────────────┘
                                 │
                                 ▼
                  ┌───────────────────────────────┐
                  │    Workflow Orchestrator      │
                  └──────┬─────────────────┬──────┘
                         │                 │
                         ▼                 ▼
          ┌────────────────────────┐    ┌────────────────────────┐
          │   ChatGPT Web Workflow │    │   Gmail Web Workflow   │
          ├────────────────────────┤    ├────────────────────────┤
          │ • Zero OpenAI API      │    │ • Zero Google Gmail API│
          │ • Focus Chrome Profile │    │ • Focus Chrome Profile │
          │ • SendInput Keystrokes │    │ • Type Subject & Body  │
          │ • Stream Wait & Read   │    │ • On-Screen Modal Gate │
          └────────────────────────┘    └───────────┬────────────┘
                                                    │
                                                    ▼
                                        ┌────────────────────────┐
                                        │ Physical Button Click  │
                                        │ (Spoken 'Yes' Rejected)│
                                        └────────────────────────┘
```

### Key V2 Invariants:
1. **Zero Cloud Web API Invariant:** Neither the OpenAI API nor the Google Gmail API are used for daily work execution. AURA operates the real web applications visibly in Google Chrome.
2. **Profile Isolation & Discovery:** Real Chrome profiles (`Personal`, `Infinity`, `College`) are parsed directly from Chrome's `Local State` JSON metadata without inspecting passwords, cookies, or history.
3. **Mandatory Physical Confirmation for Dispatch:** Final email dispatch via Gmail requires physical user click on the AURA desktop confirmation modal; voice confirmation is strictly rejected. Draft editing automatically invalidates prior confirmation tokens.
4. **Emergency Stop Integration:** Emergency STOP halts browser keystrokes, cancels DOM streaming waits, and invalidates active task plans immediately.
