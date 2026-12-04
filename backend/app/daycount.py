"""Day-count calculations supported by the bond-pricing workbench."""
from __future__ import annotations

from datetime import date
from typing import Literal

DayCount = Literal["ACT/ACT ICMA", "ACT/ACT ISDA", "ACT/365F", "ACT/360", "30E/360"]


def year_fraction(
    start: date,
    end: date,
    convention: DayCount,
    *,
    frequency: int,
    reference_start: date | None = None,
    reference_end: date | None = None,
) -> float:
    """Return a year fraction; ICMA uses the containing regular coupon reference period."""
    if end < start:
        raise ValueError("End date must be on or after start date")
    if frequency not in {1, 2, 4, 12}:
        raise ValueError("Frequency must be annual, semiannual, quarterly, or monthly")
    if start == end:
        return 0.0

    actual_days = (end - start).days
    if convention == "ACT/360":
        return actual_days / 360.0
    if convention == "ACT/365F":
        return actual_days / 365.0
    if convention == "30E/360":
        d1 = min(start.day, 30)
        d2 = min(end.day, 30)
        days_30_360 = 360 * (end.year - start.year) + 30 * (end.month - start.month) + d2 - d1
        return days_30_360 / 360.0
    if convention == "ACT/ACT ICMA":
        if reference_start is None or reference_end is None or reference_end <= reference_start:
            raise ValueError("ACT/ACT ICMA requires a valid regular coupon reference period")
        reference_days = (reference_end - reference_start).days
        return actual_days / reference_days / frequency
    if convention == "ACT/ACT ISDA":
        fraction = 0.0
        cursor = start
        while cursor < end:
            next_year = date(cursor.year + 1, 1, 1)
            segment_end = min(end, next_year)
            year_days = 366 if _is_leap(cursor.year) else 365
            fraction += (segment_end - cursor).days / year_days
            cursor = segment_end
        return fraction
    raise ValueError(f"Unsupported day-count convention: {convention}")


def add_months_from_anchor(anchor: date, months_delta: int) -> date:
    """Move from an original schedule anchor, preserving end-of-month dates without drift."""
    month_index = anchor.year * 12 + (anchor.month - 1) + months_delta
    year, zero_month = divmod(month_index, 12)
    month = zero_month + 1
    anchor_is_eom = anchor.day == _days_in_month(anchor.year, anchor.month)
    day = _days_in_month(year, month) if anchor_is_eom else min(anchor.day, _days_in_month(year, month))
    return date(year, month, day)


def _days_in_month(year: int, month: int) -> int:
    if month == 12:
        return (date(year + 1, 1, 1) - date(year, month, 1)).days
    return (date(year, month + 1, 1) - date(year, month, 1)).days


def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
