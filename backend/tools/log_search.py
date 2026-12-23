
import re
from pathlib import Path


def search_logs(logs: list[str], keywords: list[str] | None = None) -> list[dict]:
    """
    Search supplied log lines for relevant evidence.
    Read-only: does not modify any source files.
    """

    if keywords is None:
        keywords = [
            "error",
            "failed",
            "failure",
            "exception",
            "timeout",
            "warning",
            "denied",
            "unavailable",
            "429",
            "503"
        ]

    results = []

    for index, line in enumerate(logs):
        matched_keywords = [
            keyword
            for keyword in keywords
            if re.search(re.escape(keyword), line, re.IGNORECASE)
        ]

        if matched_keywords:
            results.append({
                "line_number": index + 1,
                "log": line,
                "matched_keywords": matched_keywords
            })

    return results


def search_log_file(file_path: str, keywords: list[str] | None = None) -> list[dict]:
    """Read a log file and search its contents."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"Log file not found: {path}")

    logs = path.read_text(encoding="utf-8", errors="replace").splitlines()

    return search_logs(logs, keywords)
