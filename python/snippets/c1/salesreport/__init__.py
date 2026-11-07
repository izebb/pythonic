"""salesreport: turn sales CSV files into ranked revenue reports.

Run it with: python -m salesreport --help
"""

from .config import GroupBy, Period, ReportConfig
from .errors import ExitCode, SalesReportError
from .loader import load_sales
from .report import Report, ReportRow, build_report
from .writers import get_writer, writer_names

__version__ = "1.0.0"
__all__ = [
    "ExitCode",
    "GroupBy",
    "Period",
    "Report",
    "ReportConfig",
    "ReportRow",
    "SalesReportError",
    "build_report",
    "get_writer",
    "load_sales",
    "writer_names",
]
