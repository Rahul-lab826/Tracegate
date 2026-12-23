
def inspect_schema(schema_before: list[str], schema_after: list[str]) -> dict:
    """
    Compare two schema snapshots and identify changes.
    """

    before = set(schema_before)
    after = set(schema_after)

    removed = sorted(before - after)
    added = sorted(after - before)
    unchanged = sorted(before & after)

    return {
        "schema_changed": bool(removed or added),
        "removed_columns": removed,
        "added_columns": added,
        "unchanged_columns": unchanged,
        "summary": {
            "removed_count": len(removed),
            "added_count": len(added),
            "unchanged_count": len(unchanged)
        }
    }
