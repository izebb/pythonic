import json
import logging
import sys

from churn_service.logging_setup import JsonFormatter, request_id_var


def make_record(exc_info: object = None) -> logging.LogRecord:
    record = logging.getLogger("churn_service").makeRecord(
        "churn_service", logging.ERROR, __file__, 1, "predictions", (), exc_info
    )
    record.fields = {"n": 3}
    return record


def test_log_lines_are_json_with_the_request_id() -> None:
    token = request_id_var.set("req-7")
    try:
        line = JsonFormatter().format(make_record())
    finally:
        request_id_var.reset(token)
    entry = json.loads(line)
    assert entry["event"] == "predictions"
    assert entry["request_id"] == "req-7"
    assert entry["n"] == 3


def test_errors_log_the_stack_but_not_the_message() -> None:
    age = 700 + 77  # computed, so the value is not in the source line either
    try:
        raise ValueError(f"customer C00042 has age {age}")
    except ValueError:
        entry = json.loads(JsonFormatter().format(make_record(sys.exc_info())))
    assert entry["exc_type"] == "ValueError"
    assert "test_errors_log_the_stack_but_not_the_message" in entry["stack"]
    assert "777" not in json.dumps(entry)
