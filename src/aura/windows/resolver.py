"""Deterministic Windows application catalog and alias resolver for safe launching."""

from dataclasses import dataclass
import os
from pathlib import Path
import re
from typing import Optional


@dataclass
class ResolvedApp:
    """Canonical representation of an allowlisted Windows application."""

    name: str
    canonical_id: str
    command: str
    args: list[str]
    process_names: list[str]
    window_titles: list[str]


class AppResolver:
    """Resolves human-friendly application names and aliases to verified local Windows applications."""

    # Built-in canonical catalog of safe Windows applications
    DEFAULT_CATALOG: dict[str, dict] = {
        "chrome": {
            "name": "Google Chrome",
            "aliases": ["chrome", "google chrome", "browser", "google-chrome"],
            "command": "chrome.exe",
            "process_names": ["chrome.exe"],
            "window_titles": ["Chrome", "Google Chrome"],
        },
        "notepad": {
            "name": "Notepad",
            "aliases": ["notepad", "text editor", "editor", "textedit"],
            "command": "notepad.exe",
            "process_names": ["notepad.exe", "Notepad.exe"],
            "window_titles": ["Notepad", "Untitled - Notepad"],
        },
        "calculator": {
            "name": "Calculator",
            "aliases": ["calculator", "calc"],
            "command": "calc.exe",
            "process_names": ["CalculatorApp.exe", "Calculator.exe", "calc.exe"],
            "window_titles": ["Calculator"],
        },
        "explorer": {
            "name": "File Explorer",
            "aliases": ["file explorer", "explorer", "files", "my computer", "windows explorer"],
            "command": "explorer.exe",
            "process_names": ["explorer.exe"],
            "window_titles": ["File Explorer"],
        },
        "settings": {
            "name": "Windows Settings",
            "aliases": ["settings", "windows settings", "pc settings", "system settings"],
            "command": "start ms-settings:",
            "is_uri": True,
            "process_names": ["SystemSettings.exe"],
            "window_titles": ["Settings"],
        },
        "vscode": {
            "name": "Visual Studio Code",
            "aliases": ["vscode", "vs code", "code", "visual studio code"],
            "command": "Code.exe",
            "process_names": ["Code.exe"],
            "window_titles": ["Visual Studio Code"],
        },
        "edge": {
            "name": "Microsoft Edge",
            "aliases": ["edge", "msedge", "microsoft edge"],
            "command": "msedge.exe",
            "process_names": ["msedge.exe"],
            "window_titles": ["Edge", "Microsoft Edge"],
        },
        "cmd": {
            "name": "Command Prompt",
            "aliases": ["cmd", "command prompt"],
            "command": "cmd.exe",
            "process_names": ["cmd.exe"],
            "window_titles": ["Command Prompt", "cmd.exe"],
        },
        "terminal": {
            "name": "Windows Terminal",
            "aliases": ["terminal", "windows terminal", "wt"],
            "command": "wt.exe",
            "process_names": ["WindowsTerminal.exe", "wt.exe"],
            "window_titles": ["Terminal", "Windows Terminal"],
        },
        "paint": {
            "name": "Paint",
            "aliases": ["paint", "mspaint", "draw"],
            "command": "mspaint.exe",
            "process_names": ["mspaint.exe", "PaintApp.exe"],
            "window_titles": ["Paint"],
        },
        "taskmgr": {
            "name": "Task Manager",
            "aliases": ["task manager", "taskmgr", "task-manager"],
            "command": "taskmgr.exe",
            "process_names": ["Taskmgr.exe"],
            "window_titles": ["Task Manager"],
        },
        "word": {
            "name": "Microsoft Word",
            "aliases": ["word", "winword", "microsoft word", "ms word"],
            "command": "WINWORD.EXE",
            "process_names": ["WINWORD.EXE", "winword.exe"],
            "window_titles": ["Word", "Microsoft Word"],
        },
        "excel": {
            "name": "Microsoft Excel",
            "aliases": ["excel", "microsoft excel", "ms excel", "spreadsheet"],
            "command": "EXCEL.EXE",
            "process_names": ["EXCEL.EXE", "excel.exe"],
            "window_titles": ["Excel", "Microsoft Excel"],
        },
        "powerpoint": {
            "name": "Microsoft PowerPoint",
            "aliases": ["powerpoint", "ppt", "microsoft powerpoint", "ms powerpoint"],
            "command": "POWERPNT.EXE",
            "process_names": ["POWERPNT.EXE", "powerpnt.exe"],
            "window_titles": ["PowerPoint", "Microsoft PowerPoint"],
        },
        "spotify": {
            "name": "Spotify",
            "aliases": ["spotify", "music player"],
            "command": "Spotify.exe",
            "process_names": ["Spotify.exe", "spotify.exe"],
            "window_titles": ["Spotify", "Spotify Free", "Spotify Premium"],
        },
        "slack": {
            "name": "Slack",
            "aliases": ["slack"],
            "command": "slack.exe",
            "process_names": ["slack.exe", "Slack.exe"],
            "window_titles": ["Slack"],
        },
        "discord": {
            "name": "Discord",
            "aliases": ["discord"],
            "command": "Discord.exe",
            "process_names": ["Discord.exe", "discord.exe"],
            "window_titles": ["Discord"],
        },
        "snipping_tool": {
            "name": "Snipping Tool",
            "aliases": ["snipping tool", "snip", "screen snip", "snippingtool"],
            "command": "SnippingTool.exe",
            "process_names": ["SnippingTool.exe", "ScreenClippingHost.exe"],
            "window_titles": ["Snipping Tool", "Snip & Sketch"],
        },
    }

    def __init__(self, extra_catalog: Optional[dict[str, dict]] = None) -> None:
        self.catalog = dict(self.DEFAULT_CATALOG)
        if extra_catalog:
            self.catalog.update(extra_catalog)

    def normalize_name(self, name: str) -> str:
        """Normalize input name by trimming and lowering."""
        return re.sub(r"[^a-zA-Z0-9\s_-]", "", name.strip().lower())

    def resolve(self, requested_name: str) -> tuple[Optional[ResolvedApp], Optional[str], list[str]]:
        """Resolve a requested application name.

        Returns:
            (ResolvedApp or None, error_message or None, candidate_names)
        """
        if not requested_name or not requested_name.strip():
            return None, "Application name cannot be empty.", []

        # 1. Block arbitrary executable paths or command injections
        clean_input = requested_name.strip()
        if any(sep in clean_input for sep in ["\\", "/", ":", ";", "&", "|", "`", "$"]):
            # Check if it's not a harmless known URI
            if not clean_input.startswith("ms-settings:"):
                return (
                    None,
                    f"Direct path or shell character sequence '{clean_input}' is not permitted.",
                    [],
                )

        normalized = self.normalize_name(clean_input)

        # 2. Exact match in aliases
        candidates: list[ResolvedApp] = []
        for key, entry in self.catalog.items():
            aliases = [self.normalize_name(a) for a in entry.get("aliases", [])]
            if normalized in aliases or normalized == self.normalize_name(entry["name"]):
                return (
                    ResolvedApp(
                        name=entry["name"],
                        canonical_id=key,
                        command=entry["command"],
                        args=entry.get("args", []),
                        process_names=entry.get("process_names", [entry["command"]]),
                        window_titles=entry.get("window_titles", [entry["name"]]),
                    ),
                    None,
                    [],
                )
            # Check for partial match substring
            if any(normalized in a or a in normalized for a in aliases):
                candidates.append(
                    ResolvedApp(
                        name=entry["name"],
                        canonical_id=key,
                        command=entry["command"],
                        args=entry.get("args", []),
                        process_names=entry.get("process_names", [entry["command"]]),
                        window_titles=entry.get("window_titles", [entry["name"]]),
                    )
                )

        if len(candidates) == 1:
            return candidates[0], None, []

        if len(candidates) > 1:
            cand_names = [c.name for c in candidates]
            return (
                None,
                f"Multiple applications match '{requested_name}': {', '.join(cand_names)}.",
                cand_names,
            )

        known_apps = [v["name"] for v in self.catalog.values()]
        return (
            None,
            f"Unknown application '{requested_name}'. Known applications: {', '.join(known_apps[:8])}...",
            known_apps,
        )
