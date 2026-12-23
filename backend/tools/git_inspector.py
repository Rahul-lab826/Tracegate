
from pathlib import Path
import subprocess


def inspect_git_changes(repo_path: str, limit: int = 10) -> dict:
    """
    Inspect recent Git commits without modifying the repository.
    """

    path = Path(repo_path).resolve()

    if not path.is_dir() or not (path / ".git").exists():
        return {
            "available": False,
            "reason": "Git repository not found."
        }

    result = subprocess.run(
        [
            "git", "-C", str(path),
            "log", f"-{limit}",
            "--date=iso-strict",
            "--pretty=format:%H|%ad|%s"
        ],
        capture_output=True,
        text=True,
        timeout=10,
        check=False
    )

    if result.returncode != 0:
        return {
            "available": False,
            "reason": "Unable to inspect Git history."
        }

    commits = []

    for line in result.stdout.splitlines():
        parts = line.split("|", 2)

        if len(parts) == 3:
            commits.append({
                "commit_hash": parts[0],
                "date": parts[1],
                "message": parts[2]
            })

    return {
        "available": True,
        "commit_count": len(commits),
        "commits": commits
    }
