"""daily_check.py: use revenue_tools as a module."""

import revenue_tools

print("Imported module:", revenue_tools.__name__)
print("This script:", __name__)
print("Line revenue:", revenue_tools.line_revenue(249.00, 3, 0.1))
