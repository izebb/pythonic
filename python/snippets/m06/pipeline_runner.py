"""pipeline_runner.py: run pipeline steps with logging and cleanup."""

import logging
import sys

# stdout, so the log lines and the printed statuses come out in one ordered stream
logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s",
                    stream=sys.stdout, force=True)
log = logging.getLogger("pipeline")


class DataValidationError(Exception):
    """A value in the input data breaks a rule."""


def run_pipeline(run_id, steps):
    status = "running"
    log.info("Starting pipeline %s", run_id)
    try:
        for name, step in steps:
            step()
            log.info("step %s ok", name)
        status = "success"
    except DataValidationError as err:
        log.error("step %s failed validation: %s", name, err)
        status = "failed"
    except Exception as err:
        log.exception("step %s crashed: %s", name, type(err).__name__)
        status = "crashed"
        raise
    finally:
        log.info("Finished %s status=%s", run_id, status)
    return status


def load():
    return 1200


def validate_ok():
    return 0


def validate_bad():
    raise DataValidationError("23 rows with missing customer_id")


def export_bug():
    return 1200 / 0  # a bug


first = run_pipeline("run-0001", [("load", load), ("validate", validate_ok)])
print(first)
second = run_pipeline("run-0002", [("load", load), ("validate", validate_bad),
                                   ("export", export_bug)])
print(second)
try:
    run_pipeline("run-0003", [("load", load), ("export", export_bug)])
except ZeroDivisionError:
    print("the bug reached the caller")
assert (first, second) == ("success", "failed")
