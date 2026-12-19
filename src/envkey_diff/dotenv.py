"""A small dotenv reader that keeps line numbers and never leaks values."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

KEY_RE = re.compile(r"^(?:export\s+)?(?P<key>[A-Za-z_][A-Za-z0-9_.\-]*)\s*=\s*(?P<value>.*)$")


class EnvParseError(ValueError):
    """A line in the env file could not be read as a key assignment."""

    def __init__(self, line_no: int, reason: str) -> None:
        super().__init__(f"line {line_no}: {reason}")
        self.line_no = line_no
        self.reason = reason


@dataclass(frozen=True)
class ParsedLine:
    line_no: int
    key: str
    value: str
    exported: bool
    quoted: str  # "", "'" or '"'


@dataclass
class EnvFile:
    path: str
    entries: Dict[str, ParsedLine] = field(default_factory=dict)
    duplicates: List[str] = field(default_factory=list)
    skipped: List[int] = field(default_factory=list)

    @property
    def keys(self) -> List[str]:
        return sorted(self.entries)

    def has(self, key: str) -> bool:
        return key in self.entries

    def __len__(self) -> int:
        return len(self.entries)


def _unquote(raw: str) -> tuple[str, str]:
    text = raw.strip()
    if text.startswith("#"):
        return "", ""
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        quote = text[0]
        body = text[1:-1]
        if quote == '"':
            body = body.replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"')
        return body, quote
    # An unquoted value ends at the first unescaped space followed by '#'.
    cut = text.find(" #")
    if cut >= 0:
        text = text[:cut].rstrip()
    return text, ""


def parse_env_text(text: str, path: str = "<memory>") -> EnvFile:
    """Parse dotenv text. Blank lines, comments and bad lines are recorded, not raised."""

    env = EnvFile(path=path)

    for line_no, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue

        match = KEY_RE.match(raw)
        if not match:
            env.skipped.append(line_no)
            continue

        key = match.group("key")
        value, quote = _unquote(match.group("value"))
        exported = stripped.startswith("export ")

        if key in env.entries:
            env.duplicates.append(key)
            # Last assignment wins, as in a shell.
            env.entries[key] = ParsedLine(line_no, key, value, exported, quote)
            continue

        env.entries[key] = ParsedLine(line_no, key, value, exported, quote)

    return env


def read_env_file(path: str) -> EnvFile:
    with open(path, "r", encoding="utf-8") as handle:
        return parse_env_text(handle.read(), path=path)
