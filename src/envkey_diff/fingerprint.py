"""Value fingerprints: prove two values differ without printing either."""

from __future__ import annotations

import hashlib

SECRET_KEY_HINTS = (
    "SECRET",
    "TOKEN",
    "PASSWORD",
    "PASSWD",
    "PWD",
    "API_KEY",
    "APIKEY",
    "PRIVATE",
    "CREDENTIAL",
    "AUTH",
    "SESSION",
    "COOKIE",
    "DSN",
    "CONNECTION",
    "WEBHOOK",
)

# Values that are safe to show because they are not credentials at all.
PLACEHOLDER_VALUES = {
    "",
    "changeme",
    "change-me",
    "todo",
    "none",
    "null",
    "true",
    "false",
    "0",
    "1",
}


def is_probably_secret_key(key: str) -> bool:
    upper = key.upper()
    return any(hint in upper for hint in SECRET_KEY_HINTS)


def fingerprint(value: str, length: int = 8) -> str:
    """A short, stable digest of a value. Not reversible in practice."""

    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return digest[:length]


def is_placeholder(value: str) -> bool:
    return value.strip().lower() in PLACEHOLDER_VALUES


def mask(value: str) -> str:
    """Describe a value's shape without revealing it."""

    if value == "":
        return "(empty)"
    if is_placeholder(value):
        return value
    return f"<{len(value)} chars>"
