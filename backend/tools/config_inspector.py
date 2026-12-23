
from pathlib import Path
import json


def inspect_config(file_path: str) -> dict:
    """
    Read and inspect a JSON configuration file.
    """

    path = Path(file_path)

    if not path.is_file():
        return {
            "available": False,
            "reason": "Configuration file not found."
        }

    try:
        config = json.loads(path.read_text(encoding="utf-8"))

        if not isinstance(config, dict):
            return {
                "available": False,
                "reason": "Expected a JSON object."
            }

        return {
            "available": True,
            "config_keys": sorted(config.keys()),
            "key_count": len(config)
        }

    except (json.JSONDecodeError, OSError):
        return {
            "available": False,
            "reason": "Unable to read valid JSON configuration."
        }
