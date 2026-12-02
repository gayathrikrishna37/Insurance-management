"""Small date helpers shared by several services (used for monthly charts)."""
from datetime import date


def last_months(count: int = 6) -> list[str]:
    """['2026-07', ..., '2026-12'] — the last `count` months including the current one."""
    today = date.today()
    months = []
    for back in range(count - 1, -1, -1):
        index = today.year * 12 + today.month - 1 - back
        months.append(f"{index // 12}-{index % 12 + 1:02d}")
    return months
