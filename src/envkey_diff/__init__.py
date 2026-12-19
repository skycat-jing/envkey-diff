"""envkey-diff - compare dotenv files without ever printing a value."""

from envkey_diff.dotenv import EnvFile, EnvParseError, ParsedLine, parse_env_text
from envkey_diff.compare import DiffResult, compare_env_files
from envkey_diff.fingerprint import fingerprint, is_probably_secret_key

__all__ = [
    "EnvFile",
    "EnvParseError",
    "ParsedLine",
    "parse_env_text",
    "DiffResult",
    "compare_env_files",
    "fingerprint",
    "is_probably_secret_key",
]

__version__ = "0.1.0"
