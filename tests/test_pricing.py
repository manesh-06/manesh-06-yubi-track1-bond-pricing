"""Regression tests for day counts, schedules, pricing arithmetic and request validation."""
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.daycount import add_months_from_anchor, year_fraction
from backend.app.pricing import price_bond
from backend.app.schemas import BondTerms
from backend.app.schedule import build_coupon_periods


def terms(**overrides: object) -> BondTerms:
    fields: dict[str, object] = {
        "face_value": Decimal("1000"),
        "annual_coupon_rate_pct": Decimal("0"),
        "valuation_date": date(2024, 1, 1),
        "maturity_date": date(2025, 1, 1),
        "yield_rate_pct": Decimal("5"),
        "frequency": 2,
        "day_count": "ACT/ACT ICMA",
    }
    fields.update(overrides)
    return BondTerms.model_validate(fields)


class DayCountTests(unittest.TestCase):
    def test_act_360_and_act_365_fixed(self) -> None:
        start, end = date(2024, 1, 1), date(2024, 7, 1)
        days = (end - start).days
        self.assertAlmostEqual(year_fraction(start, end, "ACT/360", frequency=2), days / 360)
        self.assertAlmostEqual(year_fraction(start, end, "ACT/365F", frequency=2), days / 365)

    def test_act_act_isda_splits_leap_year_correctly(self) -> None:
        start, end = date(2023, 12, 31), date(2024, 1, 2)
        expected = 1 / 365 + 1 / 366
        self.assertAlmostEqual(year_fraction(start, end, "ACT/ACT ISDA", frequency=2), expected)

    def test_act_act_icma_uses_coupon_reference_period(self) -> None:
        ref_start, ref_end = date(2024, 1, 1), date(2024, 7, 1)
        fraction = year_fraction(ref_start, ref_end, "ACT/ACT ICMA", frequency=2,
                                 reference_start=ref_start, reference_end=ref_end)
        self.assertAlmostEqual(fraction, 0.5)

    def test_30e_360(self) -> None:
        self.assertAlmostEqual(year_fraction(date(2024, 1, 31), date(2024, 7, 31),
                                             "30E/360", frequency=2), 0.5)

    def test_month_end_anchor_does_not_drift(self) -> None:
        maturity = date(2025, 8, 31)
        self.assertEqual(add_months_from_anchor(maturity, -6), date(2025, 2, 28))
        self.assertEqual(add_months_from_anchor(maturity, -12), date(2024, 8, 31))


class ScheduleTests(unittest.TestCase):
    def test_coupon_date_is_not_double_counted_as_future_flow(self) -> None:
        periods = build_coupon_periods(date(2024, 7, 1), date(2025, 7, 1), 2, "ACT/ACT ICMA")
        self.assertEqual([period.payment_date for period in periods], [date(2025, 1, 1), date(2025, 7, 1)])
        self.assertEqual(periods[0].accrual_start, date(2024, 7, 1))

    def test_short_first_stub_has_icma_reference_period(self) -> None:
        periods = build_coupon_periods(
            date(2026, 3, 1), date(2028, 1, 1), 2, "ACT/ACT ICMA",
            issue_date=date(2026, 1, 1), first_coupon_date=date(2026, 4, 1),
        )
        first = periods[0]
        self.assertEqual(first.accrual_start, date(2026, 1, 1))
        self.assertEqual(first.payment_date, date(2026, 4, 1))
        self.assertEqual(first.reference_start, date(2025, 10, 1))
        self.assertEqual(first.reference_end, date(2026, 4, 1))
        self.assertTrue(first.is_stub)
        self.assertAlmostEqual(first.period_year_fraction, 90 / 182 / 2)

    def test_short_final_stub_is_marked_and_accrued_by_icma_reference(self) -> None:
        periods = build_coupon_periods(
            date(2024, 1, 2), date(2025, 5, 1), 2, "ACT/ACT ICMA",
            issue_date=date(2024, 1, 1), first_coupon_date=date(2024, 7, 1),
        )
        self.assertEqual(periods[-1].accrual_start, date(2025, 1, 1))
        self.assertEqual(periods[-1].payment_date, date(2025, 5, 1))
        self.assertEqual(periods[-1].reference_start, date(2025, 1, 1))
        self.assertEqual(periods[-1].reference_end, date(2025, 7, 1))
        self.assertTrue(periods[-1].is_stub)

    def test_long_first_stub_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "long first stubs"):
            build_coupon_periods(
                date(2026, 1, 1), date(2028, 1, 1), 2, "ACT/ACT ICMA",
                issue_date=date(2026, 1, 1), first_coupon_date=date(2026, 8, 1),
            )


class PricingTests(unittest.TestCase):
    def test_zero_coupon_discounted_for_two_semiannual_periods(self) -> None:
        result = price_bond(terms())
        expected = 1000 / (1 + 0.05 / 2) ** 2
        self.assertAlmostEqual(result.dirty_price, expected, places=8)
        self.assertAlmostEqual(result.accrued_interest, 0.0)
        self.assertAlmostEqual(result.clean_price, result.dirty_price)
        self.assertEqual(len(result.cash_flows), 2)

    def test_coupon_bond_clean_dirty_identity_and_accrual(self) -> None:
        result = price_bond(terms(annual_coupon_rate_pct=Decimal("6"),
                                  valuation_date=date(2024, 4, 1)))
        self.assertAlmostEqual(result.dirty_price - result.clean_price, result.accrued_interest)
        self.assertGreater(result.accrued_interest, 0)
        self.assertAlmostEqual(result.cash_flows[0].coupon_amount, 30.0)

    def test_higher_yield_reduces_price(self) -> None:
        low = price_bond(terms(annual_coupon_rate_pct=Decimal("4"), yield_rate_pct=Decimal("3")))
        high = price_bond(terms(annual_coupon_rate_pct=Decimal("4"), yield_rate_pct=Decimal("6")))
        self.assertGreater(low.clean_price, high.clean_price)

    def test_maturity_must_follow_valuation(self) -> None:
        with self.assertRaises(ValueError):
            terms(maturity_date=date(2024, 1, 1))

    def test_yield_must_keep_periodic_discount_base_positive(self) -> None:
        with self.assertRaises(ValueError):
            terms(yield_rate_pct=Decimal("-200"), frequency=2)

    def test_near_minus_hundred_percent_yield_rejected(self) -> None:
        with self.assertRaises(ValueError):
            terms(yield_rate_pct=Decimal("-99.5"))

    def test_valuation_inside_first_stub_accrues_and_flags_cash_flows(self) -> None:
        result = price_bond(terms(
            annual_coupon_rate_pct=Decimal("6"),
            valuation_date=date(2026, 3, 1), maturity_date=date(2028, 1, 1),
            issue_date=date(2026, 1, 1), first_coupon_date=date(2026, 4, 1),
        ))
        self.assertAlmostEqual(result.accrued_interest, 30 * 59 / 182)
        self.assertTrue(result.cash_flows[0].is_stub)
        self.assertAlmostEqual(result.cash_flows[0].coupon_amount, 30 * 90 / 182)
        self.assertAlmostEqual(result.clean_price, result.dirty_price - result.accrued_interest)

    def test_issue_and_first_coupon_dates_must_be_paired(self) -> None:
        with self.assertRaisesRegex(ValueError, "supplied together"):
            terms(issue_date=date(2024, 1, 1))

    def test_issue_date_cannot_follow_valuation_date(self) -> None:
        with self.assertRaisesRegex(ValueError, "earlier than issue date"):
            terms(issue_date=date(2024, 2, 1), first_coupon_date=date(2024, 7, 1))

    def test_first_coupon_must_follow_issue_and_precede_maturity(self) -> None:
        with self.assertRaisesRegex(ValueError, "issue date < first coupon date < maturity date"):
            terms(issue_date=date(2024, 1, 1), first_coupon_date=date(2025, 1, 1))

    def test_valuation_before_issue_is_rejected_by_schedule_builder(self) -> None:
        with self.assertRaisesRegex(ValueError, "on or after issue"):
            build_coupon_periods(
                date(2023, 12, 31), date(2025, 1, 1), 2, "ACT/ACT ICMA",
                issue_date=date(2024, 1, 1), first_coupon_date=date(2024, 7, 1),
            )


if __name__ == "__main__":
    unittest.main()
