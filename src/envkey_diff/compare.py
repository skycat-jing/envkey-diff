"""Compare two parsed env files and describe the drift."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set

from envkey_diff.dotenv import EnvFile
from envkey_diff.fingerprint import fingerprint, is_placeholder, is_probably_secret_key, mask


@dataclass
class ValueChange:
    key: str
    left_fingerprint: str
    right_fingerprint: str
    secret: bool
    left_shape: str
    right_shape: str

    def render(self) -> str:
        marker = "secret" if self.secret else "value"
        return (
            f"~ {self.key}: {marker} changed "
            f"({self.left_shape} -> {self.right_shape}, "
            f"{self.left_fingerprint} -> {self.right_fingerprint})"
        )


@dataclass
class DiffResult:
    left_path: str
    right_path: str
    only_left: List[str] = field(default_factory=list)
    only_right: List[str] = field(default_factory=list)
    changed: List[ValueChange] = field(default_factory=list)
    same_keys: List[str] = field(default_factory=list)
    left_duplicates: List[str] = field(default_factory=list)
    right_duplicates: List[str] = field(default_factory=list)
    left_skipped: List[int] = field(default_factory=list)
    right_skipped: List[int] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not (self.only_left or self.only_right or self.changed)

    @property
    def drift_count(self) -> int:
        return len(self.only_left) + len(self.only_right) + len(self.changed)

    def summary(self) -> str:
        return (
            f"{len(self.only_left)} only in {self.left_path}, "
            f"{len(self.only_right)} only in {self.right_path}, "
            f"{len(self.changed)} changed, "
            f"{len(self.same_keys)} identical"
        )

    def render(self, show_same: bool = False) -> List[str]:
        lines: List[str] = []
        for key in self.only_left:
            lines.append(f"- {key}: only in {self.left_path}")
        for key in self.only_right:
            lines.append(f"+ {key}: only in {self.right_path}")
        for change in self.changed:
            lines.append(change.render())
        if show_same:
            for key in self.same_keys:
                lines.append(f"= {key}: identical")
        for path, dupes in (
            (self.left_path, self.left_duplicates),
            (self.right_path, self.right_duplicates),
        ):
            for key in dupes:
                lines.append(f"! {key}: defined more than once in {path} (last one wins)")
        for path, skipped in (
            (self.left_path, self.left_skipped),
            (self.right_path, self.right_skipped),
        ):
            for line_no in skipped:
                lines.append(f"! {path}: line {line_no} is not a key assignment")
        return lines


def compare_env_files(
    left: EnvFile, right: EnvFile, *, compare_values: bool = True
) -> DiffResult:
    """Compare two env files. Values are only ever described, never returned."""

    result = DiffResult(left_path=left.path, right_path=right.path)

    left_keys: Set[str] = set(left.entries)
    right_keys: Set[str] = set(right.entries)

    result.only_left = sorted(left_keys - right_keys)
    result.only_right = sorted(right_keys - left_keys)
    result.left_duplicates = sorted(set(left.duplicates))
    result.right_duplicates = sorted(set(right.duplicates))
    result.left_skipped = list(left.skipped)
    result.right_skipped = list(right.skipped)

    for key in sorted(left_keys & right_keys):
        left_value = left.entries[key].value
        right_value = right.entries[key].value
        if not compare_values or left_value == right_value:
            result.same_keys.append(key)
            continue

        secret = is_probably_secret_key(key) or (
            not is_placeholder(left_value) and not is_placeholder(right_value)
        )
        result.changed.append(
            ValueChange(
                key=key,
                left_fingerprint=fingerprint(left_value),
                right_fingerprint=fingerprint(right_value),
                secret=secret,
                left_shape=mask(left_value),
                right_shape=mask(right_value),
            )
        )

    return result


def keys_by_prefix(env: EnvFile, prefix: str) -> Dict[str, str]:
    """Group keys under a prefix, e.g. all SMTP_* settings, for quick review."""

    grouped: Dict[str, str] = {}
    for key in env.keys:
        if key.startswith(prefix):
            grouped[key] = mask(env.entries[key].value)
    return grouped
