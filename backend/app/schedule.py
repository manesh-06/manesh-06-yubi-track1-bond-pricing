"""Regular coupon schedule generation for the supported non-stub bond model."""
from dataclasses import dataclass
from datetime import date

from .daycount import DayCount, add_months_from_anchor, year_fraction

MONTHS_PER_YEAR = 12
FREQUENCY_MONTHS = {1: 12, 2: 6, 4: 3, 12: 1}
MAX_SCHEDULE_PERIODS = 1_200


@dataclass(frozen=True)
class CouponPeriod:
    accrual_start: date
    payment_date: date
    period_year_fraction: float
    reference_start: date
    reference_end: date
    is_stub: bool = False


def build_coupon_periods(
    valuation_date: date,
    maturity_date: date,
    frequency: int,
    convention: DayCount,
    *,
    issue_date: date | None = None,
    first_coupon_date: date | None = None,
) -> list[CouponPeriod]:
    """Return all periods with payment dates after valuation, ordered chronologically."""
    if maturity_date <= valuation_date:
        raise ValueError("Maturity date must be after valuation date")
    months = FREQUENCY_MONTHS.get(frequency)
    if months is None:
        raise ValueError("Unsupported coupon frequency")

    if (issue_date is None) != (first_coupon_date is None):
        raise ValueError("Issue date and first coupon date must be supplied together")
    if issue_date is not None and first_coupon_date is not None:
        if not issue_date <= valuation_date < maturity_date:
            raise ValueError("Valuation date must fall on or after issue and before maturity")
        if not issue_date < first_coupon_date < maturity_date:
            raise ValueError("Stub schedule requires issue date < first coupon date < maturity date")
        if first_coupon_date > add_months_from_anchor(issue_date, months):
            raise ValueError("Only a short first coupon stub is supported; long first stubs are rejected")
        dates = [first_coupon_date]
        n = 1
        while True:
            next_date = add_months_from_anchor(first_coupon_date, n * months)
            if next_date >= maturity_date:
                break
            dates.append(next_date)
            n += 1
            if n > MAX_SCHEDULE_PERIODS:
                raise ValueError("Bond schedule exceeds the supported 100-year horizon")
        if dates[-1] != maturity_date:
            dates.append(maturity_date)
        all_periods: list[CouponPeriod] = []
        start = issue_date
        for index, pay_date in enumerate(dates):
            is_first_stub = index == 0 and pay_date != add_months_from_anchor(issue_date, months)
            expected_next = add_months_from_anchor(start, months)
            is_last_stub = index == len(dates) - 1 and pay_date != expected_next
            if is_last_stub and pay_date > expected_next:
                raise ValueError("Only a short last coupon stub is supported; long last stubs are rejected")
            is_stub = is_first_stub or is_last_stub
            if index == 0:
                ref_end = pay_date
                ref_start = add_months_from_anchor(pay_date, -months)
            elif is_last_stub:
                ref_start = start
                ref_end = add_months_from_anchor(start, months)
            else:
                ref_start, ref_end = start, pay_date
            fraction = year_fraction(
                start, pay_date, convention, frequency=frequency,
                reference_start=ref_start, reference_end=ref_end,
            )
            if fraction <= 0:
                raise ValueError("Coupon schedule produced a non-positive accrual period")
            if pay_date > valuation_date:
                all_periods.append(CouponPeriod(start, pay_date, fraction, ref_start, ref_end, is_stub))
            start = pay_date
        return all_periods

    future_dates: list[date] = []
    n = 0
    while n <= MAX_SCHEDULE_PERIODS:
        payment_date = add_months_from_anchor(maturity_date, -n * months)
        if payment_date <= valuation_date:
            previous_coupon = payment_date
            break
        future_dates.append(payment_date)
        n += 1
    else:
        raise ValueError("Bond schedule exceeds the supported 100-year horizon")

    periods: list[CouponPeriod] = []
    accrual_start = previous_coupon
    for payment_date in reversed(future_dates):
        fraction = year_fraction(
            accrual_start,
            payment_date,
            convention,
            frequency=frequency,
            reference_start=accrual_start,
            reference_end=payment_date,
        )
        if fraction <= 0:
            raise ValueError("Coupon schedule produced a non-positive accrual period")
        periods.append(CouponPeriod(accrual_start, payment_date, fraction, accrual_start, payment_date, False))
        accrual_start = payment_date
    return periods
