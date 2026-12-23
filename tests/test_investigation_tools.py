
from backend.tools.log_search import search_logs
from backend.tools.schema_inspector import inspect_schema


def test_log_search():
    logs = [
        "Pipeline started",
        "ERROR: Database connection failed",
        "Pipeline completed"
    ]

    result = search_logs(logs)

    assert len(result) == 1
    assert result[0]["line_number"] == 2


def test_schema_inspector():
    before = ["customer_id", "name", "email"]
    after = ["client_id", "name", "email"]

    result = inspect_schema(before, after)

    assert result["schema_changed"] is True
    assert result["removed_columns"] == ["customer_id"]
    assert result["added_columns"] == ["client_id"]


if __name__ == "__main__":
    test_log_search()
    test_schema_inspector()
    print("All investigation tool tests passed!")
