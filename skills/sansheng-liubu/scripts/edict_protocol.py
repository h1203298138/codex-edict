"""Parse the Codex Edict command protocol without triggering ordinary messages."""

from dataclasses import dataclass
from typing import Optional


DEPARTMENTS = ("礼部", "户部", "兵部", "刑部", "工部", "吏部")


@dataclass(frozen=True)
class Command:
    kind: str
    raw: str
    content: str = ""
    department: Optional[str] = None


EXACT_COMMANDS = {
    "上朝": "court_start",
    "启奏": "report",
    "有何进展": "report",
    "门下省复审": "review",
    "急递：停": "pause",
    "新朝伊始": "reset",
}


def parse_command(text: str) -> Command:
    """Return a structured protocol command only for exact supported phrases."""
    raw = text or ""
    normalized = raw.strip()
    exact_kind = EXACT_COMMANDS.get(normalized)
    if exact_kind:
        return Command(kind=exact_kind, raw=raw)

    if normalized.startswith("朕有旨："):
        content = normalized[len("朕有旨：") :].strip()
        if content:
            return Command(kind="create_task", raw=raw, content=content)
        return Command(kind="ordinary", raw=raw)

    if normalized.startswith("着") and "办理：" in normalized:
        prefix, content = normalized.split("办理：", 1)
        department = prefix[1:].strip()
        content = content.strip()
        if department in DEPARTMENTS and content:
            return Command(
                kind="create_task",
                raw=raw,
                content=content,
                department=department,
            )

    return Command(kind="ordinary", raw=raw)

