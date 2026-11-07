"""What mypy sees after decoration."""

from typing import reveal_type

from ex_x02_timed import scale

reveal_type(scale)
scale([21.0, 21.9], factor="1.8")
