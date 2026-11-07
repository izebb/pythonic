"""Expected problems, each with the exit code that the command returns."""

from enum import IntEnum


class ExitCode(IntEnum):
    """Exit codes of the salesreport command."""

    OK = 0
    DATA_ERROR = 1  # the input cannot give a trustworthy report
    USAGE_ERROR = 2  # bad command-line arguments (argparse exits with 2)
    OUTPUT_ERROR = 3  # the report cannot be written
    PIPE_CLOSED = 141  # the reader of stdout stopped early: 128 + SIGPIPE (13)


class SalesReportError(Exception):
    """Base class: a problem the user can fix, with a one-line message."""

    exit_code = ExitCode.DATA_ERROR


class InputError(SalesReportError):
    """An input path is missing, is not UTF-8 text or holds no CSV files."""


class SchemaError(SalesReportError):
    """The input lacks a column that the report needs."""


class DataError(SalesReportError):
    """The input is empty, has no valid rows or has too many invalid rows."""


class OutputError(SalesReportError):
    """The report file cannot be written."""

    exit_code = ExitCode.OUTPUT_ERROR
