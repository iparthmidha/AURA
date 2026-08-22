# AURA — Agent Engineering Instructions

This document is the permanent engineering rulebook for every AI coding agent operating on the AURA codebase. Every implementation agent must read, understand, and strictly follow these instructions without exception.

---

## 1. Authority & Source-of-Truth Hierarchy

When evaluating requirements, designs, and implementation constraints, agents must observe the following strict hierarchy of authority:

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
 │    Defines implementation rules, boundaries, and workflows. │
 ├─────────────────────────────────────────────────────────────┤
 │ 5. README.md (Human-Facing Overview & Setup Guide)          │
 │    General documentation; never overrides 1, 2, 3, or 4.    │
 └─────────────────────────────────────────────────────────────┘
```

### Hierarchy Rules:
1. **[PRD.md](file:///c:/projects/AURA/PRD.md):** Absolute product source of truth. Implementation agents must never silently weaken, reinterpret, alter, or bypass a PRD requirement.
2. **[DESIGN.md](file:///c:/projects/AURA/DESIGN.md):** Visual source of truth. Defines design tokens, typographic hierarchy, color systems, and interaction styling.
   * *Critical Adaptation Rule:* `DESIGN.md` is derived from Apple design analysis, but **AURA is a native Windows 11 desktop assistant, NOT an Apple website or ecommerce store**.
   * Agents must adapt visual tokens to a Windows desktop client and **must NOT** reproduce website-specific structures (e.g., ecommerce product tiles, store grids, website headers/footers, configurators, or mobile web layouts).
3. **[TECH_STACK.md](file:///c:/projects/AURA/TECH_STACK.md):** Approved technology source of truth. Defines locked programming languages, frameworks, desktop runtimes, ML engines, and automation libraries. Agents must read `TECH_STACK.md` before implementation, must never substitute a locked technology without explicit approval, and if a task appears to require violating `TECH_STACK.md`, must **STOP** and report it.
4. **[AGENTS.md](file:///c:/projects/AURA/AGENTS.md):** The engineering rulebook governing how code is planned, structured, verified, and reported.
5. **[README.md](file:///c:/projects/AURA/README.md):** High-level overview and setup instructions. It does not dictate product requirements or engineering authority.
6. **Conflict Resolution:** If any discrepancy arises between documents, **STOP immediately and report the contradiction**. Never resolve conflicts silently.

---

## 2. Incremental Development Lifecycle

AURA must be built strictly in small, testable, verifiable increments. Agents must never attempt to build the entire assistant or large multi-feature blocks in a single pass.

### Standard Execution Workflow:
1. **Understand:** Read and comprehend one narrowly scoped, atomic task.
2. **Inspect:** Inspect all existing relevant code, interfaces, state ownership, dependencies, and tests before making edits.
3. **Plan:** Produce a clear, concise implementation plan for any non-trivial modification.
4. **Implement:** Modify only the minimum necessary files required for the immediate task.
5. **Test:** Execute focused unit, integration, or synthetic tests for the modified functionality.
6. **Regression Check:** Verify that existing functionality remains completely intact.
7. **Report:** Output a standardized implementation report with honest verification evidence.
8. **Stop:** End execution immediately. **Do NOT proactively proceed to the next feature.**

---

## 3. Scope Discipline & Change Control

Agents must implement **ONLY** what the current task explicitly requests.

### Forbidden Agent Behaviors:
* "While I was here, I also implemented..."
* Proactively coding future roadmap items.
* Adding unrequested settings, toggles, or configuration flags.
* Creating speculative API surfaces, hooks, or abstractions "for future use."
* Refactoring or redesigning working subsystems without a task-directed requirement.
* Installing packages or libraries because they "might be useful later."
* Introducing unprompted background tasks or silent monitoring routines.

> [!IMPORTANT]
> If you discover an adjacent improvement, bug, or architectural need, **document it as a recommendation in your final report**. Do **NOT** implement it without explicit user approval.

---

## 4. Architecture & Technology Policy

### No Silent Architecture Rewrites
Major structural or architectural modifications require explicit user approval. Prohibited unilateral changes include:
* Switching the UI framework, windowing engine, or runtime language.
* Replacing the core AI provider abstraction or local/cloud routing architecture.
* Modifying the underlying database or memory storage model.
* Changing the speech-to-text (STT) or text-to-speech (TTS) engines.
* Altering the application lifecycle (e.g., background vs. tray behavior).
* Reorganizing directory structures or project file layouts.
* Introducing webviews or browser wrappers in place of native desktop architecture.
* Silently substituting local offline processing with cloud dependencies.

### Respecting Approved Stack & Benchmark Decisions
The core runtime, GUI framework, database, automation libraries, and ML engine wrappers are permanently locked in [TECH_STACK.md](file:///c:/projects/AURA/TECH_STACK.md). Specific model checkpoints and hardware-tuning parameters remain benchmark-dependent (e.g., exact local LLM weights/quantization, exact STT/TTS checkpoints, cloud provider selection, and default hotkeys).

When a task reaches one of these benchmark-dependent decisions:
1. Benchmark realistic checkpoint options within the locked engine wrapper against target hardware and Windows 11 compatibility.
2. Evaluate trade-offs (latency, resource usage, privacy, reliability, maintainability).
3. Recommend the optimal checkpoint/configuration with evidence.
4. Benchmark-dependent model/config choices may be evaluated and selected without replacing their locked surrounding engine/runtime.

---

## 5. Privacy, Audio & Screen Invariants

Privacy invariants in AURA are absolute and non-negotiable.

### Master State Invariants
* **When `INACTIVE`:**
  * Complete microphone isolation (audio hardware unhooked / closed).
  * Zero voice capture, buffering, or wake-word listening.
  * Zero passive background listening or hidden audio processing.
  * Zero continuous screen capture or ambient visual recording.
* **Separation of Permissions:**
  * Permission to **Access** data $\neq$ Permission to **Process** data $\neq$ Permission to **Transmit** data $\neq$ Permission to **Act**.
  * Never conflate these distinct security boundaries.

### Microphone & Audio Rules
* No component may bypass the master `ACTIVE` / `INACTIVE` state engine.
* Never create hidden audio capture threads or persistent background listeners.
* **Prohibition on Raw Audio Persistence:** Raw voice audio streams and acoustic recordings must **NEVER** be persistently saved to disk. Temporary in-memory buffering is permitted only during active transcription.

### Screen Awareness Rules
* Screen access must be strictly **task-scoped and on-demand** (e.g., user explicitly asks *"Look at this screen"*).
* Permanent screen recording, background frame scraping, or visual tracking is strictly prohibited.
* Temporary frame buffers and screenshots must be discarded immediately after the analysis task completes.
* **Sight $\neq$ Action:** Permission to inspect a screen does **NOT** grant authorization to click, type, submit, delete, or purchase.

### Cloud Data Boundaries
* Local files, screenshots, clipboard contents, private documents, and structured memory must **never be silently transmitted** to cloud AI endpoints.
* If a complex task mandates cloud model escalation, the agent must notify the user and obtain explicit permission first.
* Always prefer local processing whenever locally feasible.

### Memory & Secret Isolation
* **Prohibited in Memory:** Never store raw conversation transcripts, raw audio, passwords, OTPs, authentication tokens, API keys, private keys, or payment card details.
* **Structured Fact Memory:** Persistent long-term memory must consist exclusively of structured semantic facts (e.g., `preferred_browser = Chrome`).
* Memory management must provide full support for user inspection, editing, individual item deletion, and total database purging.

---

## 6. Safety, Permissions & Tool-First Automation

### Deterministic Tool-First Pipeline
AURA interacts with the operating system through explicit, registered, validated tools—never through arbitrary LLM code execution.

```
 [Spoken Request] ──► [Intent Router] ──► [Select Registered Tool]
                                                    │
                                                    ▼
 [Report Outcome] ◄── [Verify Result] ◄── [Execute Tool] ◄── [Permission / Safety Gate]
```

* Every tool must have strictly typed input parameters, isolated execution boundaries, explicit validation, deterministic error handling, and post-action verification.
* Never grant AI models direct, unconstrained access to OS shells, filesystems, or input devices when a structured tool can fulfill the task.

### Mandatory Confirmation Model
* **Routine Actions (Autonomous):** Launching apps, reading files, adjusting volume/brightness, web navigation, window management, taking screenshots.
* **Risky / Destructive Actions (Confirmation Mandatory):** Deleting files/folders, system shutdown/restart, software install/uninstall, final email/message dispatch, financial payments/bookings, AI-generated terminal execution, entering sensitive form data.
* **On-Screen Confirmation Rule:** For risky or destructive actions, **spoken confirmation alone is strictly prohibited**. A physical, visible on-screen dialog must be presented and clicked by the user to prevent ambient voice spoofing.
* **Workstation Lock Safety:** Sensitive actions, screen capture, and confirmation prompts must be strictly blocked while Windows is locked.

### Terminal & PowerShell Safety
* Predefined, typed system tools must always be preferred over shell commands.
* If an AI-generated terminal/PowerShell command is genuinely required:
  1. Present the exact command string in plain view.
  2. Explain its precise effect and potential side-effects in clear language.
  3. Require physical on-screen confirmation before execution.
  4. Never execute commands silently, via encoded payloads (e.g., Base64), or via hidden background processes.
  5. Strictly block destructive disk operations, security/firewall modifications, and silent download-and-execute one-liners.

### Action Verification
* Execution does not imply success. After triggering an OS action (e.g., opening an application or moving a file), AURA must inspect system state to verify actual outcome.
* If verification fails or is uncertain, report the failure honestly. **Never fabricate success.**

### Emergency Stop
* The global Emergency Stop (triggered via voice command or hotkey) is an uncompromisable system invariant.
* When triggered, all automation engines must immediately release mouse/keyboard hooks, abort child processes, cancel pending requests, and enter a safe state.

---

## 7. System, Terminal & Dependency Isolation

### Project & Environment Isolation
* All dependencies must be isolated to the dedicated project virtual environment.
* Never install packages globally or modify system-wide Python environments.
* When diagnosing environment issues, explicitly log the active interpreter path, Python version, and package manifest.

### System Modification Boundaries
The following actions are **strictly forbidden** without explicit user review and approval:
* Modifying the global Windows `PATH` or environment variables.
* Editing the Windows Registry.
* Modifying graphics/NVIDIA driver configurations.
* Installing machine-wide SDKs, runtimes, or system packages.
* Altering Windows Defender, firewall, UAC, or security policies.
* Executing elevated administrator commands.
* Modifying system files outside the workspace directory.

### Dependency Management Protocol
Before introducing any new dependency:
1. State the exact technical justification.
2. Confirm that no existing dependency in the project already satisfies the requirement.
3. Validate Windows 11 compatibility and maintainer reputation.
4. Update the project dependency manifest (`requirements.txt` or equivalent).

### Secrets Management
* Never hardcode API keys, secrets, or credentials in source code.
* Store local secrets in `.env` or secure configuration stores excluded from version control.
* Never print secrets in terminal logs, stack traces, screenshots, or audit logs.

---

## 8. Reliability, Concurrency & Error Handling

### Concurrency & UI Responsiveness
* All long-running operations (audio capture, model inference, downloads, file searches, browser automation) must run asynchronously off the main UI thread.
* Concurrency mechanisms must have strict lifecycle management: no orphan threads, no runaway loops, clean teardown, and explicit cancellation tokens.

### No Silent Fallbacks
Never mask failures by silently changing execution strategy:
* If local GPU acceleration fails, **do not silently drop to CPU** without logging and reporting.
* If local inference fails, **do not silently route data to cloud endpoints**.
* If an automation tool fails, **do not silently substitute an unapproved framework**.
* Report the exact failure and seek direction when a fallback impacts privacy, latency, or architecture.

### Defensive Error Handling
* Avoid empty `except:` or generic catch-all blocks that swallow diagnostic information.
* Preserve stack traces and diagnostic context while preventing secret leakage.
* In multi-step workflows, if an operation partially completes, report the exact partial state honestly.

---

## 9. Code Quality, Modularity & Documentation

### Code Standards
* **Clarity over Cleverness:** Write human-readable, maintainable code with clear naming, explicit control flow, and comprehensive type hints.
* **Modular Separation:** Separate concerns cleanly (UI layer, audio pipeline, tool execution, AI router, storage, system automation). Avoid giant monolithic files.
* **No Speculative Abstractions:** Create abstractions only when they provide a clear boundary, testability, or security benefit.
* **Explainability:** Generated code must be clean and structured so that a developer can inspect, debug, and learn from it.

### Documentation & Comments
* Comments should explain **why** a non-obvious pattern, platform workaround, or security boundary exists—not restate what the code does.
* Update documentation only when a task materially affects setup, dependencies, interfaces, or user behavior.

---

## 10. Verification, Testing & Reporting Standards

### Multi-Tiered Testing Strategy
Every implementation task must include concrete verification:
1. **Unit & Synthetic Tests:** Validate core algorithms, parsers, tool validations, and state machines.
2. **Integration Tests:** Validate end-to-end tool execution and error propagation.
3. **Manual Hardware/UX Checks:** Passing unit tests alone is insufficient for hardware- and OS-facing features. Request manual verification for:
   * Real microphone capture and audio quality.
   * Spoken barge-in / interruption latency.
   * UI rendering, responsiveness, and state changes.
   * Mouse/keyboard automation and physical on-screen confirmation prompts.
   * Windows lock, sleep, and system tray lifecycle events.

### Test Integrity & Evidence
* If a test fails, **STOP and diagnose the root cause**. Never weaken test assertions or remove test cases to simulate a pass.
* Never make unsubstantiated claims such as *"fully tested"* or *"production ready"*. Clearly distinguish between what was unit-tested, mocked, manually verified, or left untested.

---

## 11. Design System & UI Implementation Rules

When implementing UI components:
* Consult [DESIGN.md](file:///c:/projects/AURA/DESIGN.md) as the visual design-language reference.
* Adhere strictly to the defined color palette, typography hierarchy, spacing scale, corner radii, and visual restraint.
* **Desktop Adaptation:** Adapt tokens to a native Windows 11 desktop assistant. Do not copy website-specific layouts or ecommerce patterns.
* **Aesthetics:** Maintain a clean, calm, premium desktop aesthetic. Avoid stereotypical "AI HUD" tropes (excessive neon glows, sci-fi circles, or cluttered dashboards).
* **Font Compliance:** Do not extract, redistribute, or depend on proprietary Apple font files. Use approved system or open-source equivalents (e.g., `system-ui`, `-apple-system`, `Inter`) configured with appropriate letter-spacing and line-height.

---

## 12. Standard Implementation Report Format

At the conclusion of every implementation task, output a structured report using the following format:

```markdown
### Scope
[Summary of the requested task]

### Files Changed
* [NEW/MODIFY/DELETE] [filename](file:///path/to/file) - [Brief description]

### Dependencies
* [Added/Removed/Modified dependencies with technical justification, or "None"]

### Implementation Summary
[Concise explanation of structural and logic changes]

### Verification & Testing
* **Automated Tests:** [Commands run, tests executed, and exact outcomes]
* **Manual Verification:** [Physical checks performed or requested from user]

### Result
[PASS | PARTIAL | BLOCKED | FAIL]

### Known Limitations & Open Items
[Any unverified edges, mocked components, or deferred functionality]

### Environment Changes
[Explicitly list any packages installed or config modified, or "None"]

### Next Step
[Logical follow-up task — do NOT implement automatically]
```

---

## 13. Execution Stopping Rules & Final Principle

### When an Agent Must STOP:
* The scoped implementation task is complete and verified.
* An ambiguous requirement arises that materially impacts behavior or security.
* A major technical decision or architectural fork requires user selection.
* A required dependency is incompatible or requires system-wide changes.
* A test failure exposes an architectural blocker.
* Completing the task would violate the single-increment policy.

### The Final Engineering Principle:
> **AURA derives its strength from deliberate, modular, testable, and controlled capabilities. Maximize correctness, understandability, safety, privacy, responsiveness, and verifiability over raw lines of generated code. A small, fully verified increment is infinitely superior to a large, unverified implementation.**
