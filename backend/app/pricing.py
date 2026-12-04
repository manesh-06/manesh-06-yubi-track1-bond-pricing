"""Deterministic fixed-coupon bond pricing for regular, maturity-anchored schedules."""
from __future__ import annotations

from datetime import date
import math
from typing import TypedDict

from .daycount import year_fraction
from .market_data import MarketCurve
from .schedule import build_coupon_periods
from .schemas import BondTerms, PriceResponse


FORMULA = "Dirty price = Σ cash_flow_i / (1 + annual_yield / frequency) ^ discount_periods_i; clean price = dirty price − accrued interest."


class CashFlowData(TypedDict):
    accrual_start: date
    payment_date: date
    coupon_amount: float
    principal_amount: float
    total_cash_flow: float
    period_year_fraction: float
    discount_periods: float
    discount_factor: float
    present_value: float
    is_stub: bool


def price_bond(terms: BondTerms, market_curve: MarketCurve | None = None) -> PriceResponse:
    """Price a regular fixed-rate bond using either a flat yield or a zero curve."""
    periods = build_coupon_periods(
        terms.valuation_date, terms.maturity_date, terms.frequency, terms.day_count,
        issue_date=terms.issue_date, first_coupon_date=terms.first_coupon_date,
    )
    if not periods:
        raise ValueError("No future coupon periods remain")

    face = float(terms.face_value)
    coupon_rate = float(terms.annual_coupon_rate_pct) / 100.0
    coupon_amount = face * coupon_rate / terms.frequency
    periodic_yield = float(terms.yield_rate_pct) / 100.0 / terms.frequency
    denominator_base = 1.0 + periodic_yield
    if denominator_base <= 0:
        raise ValueError("Yield produces a non-positive discount base")

    accrued_fraction = year_fraction(
        periods[0].accrual_start,
        terms.valuation_date,
        terms.day_count,
        frequency=terms.frequency,
        reference_start=periods[0].reference_start,
        reference_end=periods[0].reference_end,
    )
    accrued_interest = face * coupon_rate * accrued_fraction

    first_period = periods[0]
    first_remaining_fraction = year_fraction(
        terms.valuation_date,
        first_period.payment_date,
        terms.day_count,
        frequency=terms.frequency,
        reference_start=first_period.reference_start,
        reference_end=first_period.reference_end,
    ) / (1.0 / terms.frequency)

    rows: list[CashFlowData] = []
    dirty_price = 0.0
    for index, period in enumerate(periods):
        discount_periods = max(0.0, first_remaining_fraction) + index
        principal = face if period.payment_date == terms.maturity_date else 0.0
        flow_coupon = face * coupon_rate * period.period_year_fraction if period.is_stub else coupon_amount
        total_cash_flow = flow_coupon + principal
        if market_curve is None:
            discount_factor = math.pow(denominator_base, -discount_periods)
        else:
            tenor_years = discount_periods / terms.frequency
            zero_rate_pct = market_curve.zero_rate(tenor_years)
            market_base = 1.0 + zero_rate_pct / 100.0 / terms.frequency
            if market_base <= 0:
                raise ValueError("Market curve produces a non-positive discount base")
            discount_factor = math.pow(market_base, -discount_periods)
        present_value = total_cash_flow * discount_factor
        dirty_price += present_value
        rows.append({
            "accrual_start": period.accrual_start,
            "payment_date": period.payment_date,
            "coupon_amount": flow_coupon,
            "principal_amount": principal,
            "total_cash_flow": total_cash_flow,
            "period_year_fraction": period.period_year_fraction,
            "discount_periods": discount_periods,
            "discount_factor": discount_factor,
            "present_value": present_value,
            "is_stub": period.is_stub,
        })

    clean_price = dirty_price - accrued_interest
    effective_yield_pct = float(terms.yield_rate_pct)
    if market_curve is not None:
        # Report the flat nominal yield equivalent to the curve-derived dirty price.
        # This lets the existing sensitivity view use a consistent base valuation.
        low, high = -99.0, 1_000.0
        for _ in range(160):
            mid = (low + high) / 2.0
            base = 1.0 + mid / 100.0 / terms.frequency
            trial = sum(float(row["total_cash_flow"]) / math.pow(base, float(row["discount_periods"])) for row in rows)
            if trial > dirty_price:
                low = mid
            else:
                high = mid
        effective_yield_pct = (low + high) / 2.0
    sensitivity: list[dict[str, float]] = []
    minimum_yield_pct = -99.0
    for shift_bps in (-200, -100, 0, 100, 200):
        scenario_yield = max(minimum_yield_pct, effective_yield_pct + shift_bps / 100.0)
        scenario_base = 1.0 + scenario_yield / 100.0 / terms.frequency
        scenario_dirty = sum(float(row["total_cash_flow"]) / math.pow(scenario_base, float(row["discount_periods"])) for row in rows)
        sensitivity.append({
            "yield_rate_pct": scenario_yield,
            "clean_price_per_100": (scenario_dirty - accrued_interest) / face * 100.0,
        })

    return PriceResponse(
        face_value=face,
        annual_coupon_rate_pct=float(terms.annual_coupon_rate_pct),
        valuation_date=terms.valuation_date,
        maturity_date=terms.maturity_date,
        yield_rate_pct=effective_yield_pct,
        frequency=terms.frequency,
        day_count=terms.day_count,
        accrued_interest=accrued_interest,
        dirty_price=dirty_price,
        clean_price=clean_price,
        clean_price_per_100=clean_price / face * 100.0,
        coupon_cash_flow=coupon_amount,
        cash_flows=rows,
        sensitivity=sensitivity,
        formula=(FORMULA if market_curve is None else
                 "Dirty price = Σ cash_flow_i × curve_discount_factor(tenor_i); zero rates are linearly interpolated by tenor and compounded at coupon frequency. Clean price = dirty price − accrued interest."),
        discounting_basis="market_zero_curve" if market_curve is not None else "flat_yield",
        market_curve_id=market_curve.curve_id if market_curve is not None else None,
        market_curve_source=market_curve.source if market_curve is not None else None,
        market_curve_as_of_date=market_curve.as_of_date if market_curve is not None else None,
    )


def synthetic_examples(as_of: date | None = None) -> list[dict[str, object]]:
    """Return pedagogical sample terms; none are sourced from market instruments."""
    anchor = as_of or date.today()
    samples = [
        ("syn-2y", "SYNTHETIC · 2Y NOTE", "Short maturity · 3.00% coupon", 1000.0, 3.0, 24, 3.5, 2),
        ("syn-5y", "SYNTHETIC · 5Y NOTE", "Benchmark-style tenor · 4.25% coupon", 1000.0, 4.25, 60, 4.0, 2),
        ("syn-10y", "SYNTHETIC · 10Y BOND", "Long duration · 5.50% coupon", 1000.0, 5.5, 120, 5.0, 2),
    ]
    return [
        {
            "id": sample[0],
            "label": sample[1],
            "description": sample[2],
            "face_value": sample[3],
            "annual_coupon_rate_pct": sample[4],
            "maturity_date": _anchored_future_date(anchor, sample[5]),
            "yield_rate_pct": sample[6],
            "frequency": sample[7],
            "day_count": "ACT/ACT ICMA",
        }
        for sample in samples
    ]


def _anchored_future_date(anchor: date, months: int) -> date:
    from .daycount import add_months_from_anchor

    return add_months_from_anchor(anchor, months)
