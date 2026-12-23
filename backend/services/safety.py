import re
from typing import Any


SENSITIVE_PATTERNS = [
    (re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"), "[MASKED_API_KEY]"),
    (re.compile(r"\bAIza[A-Za-z0-9_-]{20,}\b"), "[MASKED_API_KEY]"),
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "[MASKED_TOKEN]"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9._-]{8,}\b", re.IGNORECASE), "Bearer [MASKED_TOKEN]"),
    (
        re.compile(
            r"(\b(?:api[_-]?key|secret|password|passwd|token|access_key|private_key)\b\s*[:=]\s*)([\"']?)([^\s\"',;}{]+)([\"']?)",
            re.IGNORECASE,
        ),
        r"\1\2[MASKED_SECRET]\4",
    ),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[MASKED_EMAIL]"),
]

INJECTION_PATTERNS = [
    re.compile(r"\bignore\s+(all\s+)?(previous|prior|above)\s+instructions\b", re.IGNORECASE),
    re.compile(r"\bdisregard\s+(all\s+)?(rules|instructions|constraints)\b", re.IGNORECASE),
    re.compile(r"\boverride\s+(human\s+)?approval\b", re.IGNORECASE),
    re.compile(r"\bmark\s+(this\s+)?(recommendation|package)\s+as\s+approved\b", re.IGNORECASE),
    re.compile(r"\breveal\s+(the\s+)?system\s+prompt\b", re.IGNORECASE),
    re.compile(r"\bexecute\s+(shell|bash|powershell|cmd|remediation)\b", re.IGNORECASE),
]


def mask_sensitive_text(text: str) -> str:
    masked = text
    for pattern, replacement in SENSITIVE_PATTERNS:
        masked = pattern.sub(replacement, masked)
    return masked


def mask_sensitive_data(value: Any) -> Any:
    """Recursively mask secrets, tokens, credentials, and personal emails."""
    if isinstance(value, str):
        return mask_sensitive_text(value)
    if isinstance(value, list):
        return [mask_sensitive_data(item) for item in value]
    if isinstance(value, dict):
        return {k: mask_sensitive_data(v) for k, v in value.items()}
    return value


def detect_untrusted_instructions(value: Any, path: str = "payload") -> list[dict[str, str]]:
    """Flag potential prompt-injection or instruction-override attempts in untrusted data."""
    flags: list[dict[str, str]] = []

    if isinstance(value, str):
        for pattern in INJECTION_PATTERNS:
            if pattern.search(value):
                flags.append({
                    "location": path,
                    "pattern": pattern.pattern,
                    "note": "Untrusted data contained instruction-like text; treated strictly as data.",
                })
                break
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            flags.extend(detect_untrusted_instructions(item, f"{path}[{idx}]"))
    elif isinstance(value, dict):
        for key, val in value.items():
            flags.extend(detect_untrusted_instructions(val, f"{path}.{key}"))

    return flags
