"""Tests for sourced curve snapshots and the separate demand-analysis module."""
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.elasticity import estimate_price_elasticity
from backend.app.market_data import CurvePoint, import_curve
from backend.app.pricing import price_bond
from backend.app.schemas import BondTerms


class MarketCurveTests(unittest.TestCase):
    def setUp(self) -> None:
        self.curve = import_curve(
            as_of_date=date(2026, 12, 4), currency="USD", source="Test fixture",
            points=[CurvePoint(1.0, 3.0), CurvePoint(5.0, 5.0)],
        )

    def test_interpolates_zero_rates_and_flat_extrapolates(self) -> None:
        self.assertAlmostEqual(self.curve.zero_rate(3.0), 4.0)
        self.assertAlmostEqual(self.curve.zero_rate(7.0), 5.0)

    def test_imported_curve_has_stable_id_and_provenance(self) -> None:
        repeated = import_curve(
            as_of_date=date(2026, 12, 4), currency="usd", source="Test fixture",
            points=[CurvePoint(5.0, 5.0), CurvePoint(1.0, 3.0)],
        )
        self.assertEqual(self.curve.curve_id, repeated.curve_id)
        self.assertEqual(repeated.source, "Test fixture")
        self.assertFalse(repeated.is_synthetic)

    def test_curve_pricing_returns_curve_lineage_and_equivalent_yield(self) -> None:
        terms = BondTerms.model_validate({
            "face_value": Decimal("1000"), "annual_coupon_rate_pct": Decimal("4.25"),
            "valuation_date": date(2026, 12, 4), "maturity_date": date(2031, 12, 4),
            "yield_rate_pct": Decimal("4"), "frequency": 2,
            "day_count": "ACT/ACT ICMA", "market_curve_id": self.curve.curve_id,
        })
        result = price_bond(terms, self.curve)
        self.assertEqual(result.discounting_basis, "market_zero_curve")
        self.assertEqual(result.market_curve_id, self.curve.curve_id)
        self.assertEqual(result.market_curve_source, "Test fixture")
        self.assertAlmostEqual(result.sensitivity[2].clean_price_per_100, result.clean_price_per_100, places=6)

    def test_invalid_curve_tenors_rejected(self) -> None:
        with self.assertRaises(ValueError):
            import_curve(as_of_date=date(2026, 1, 1), currency="USD", source="bad",
                         points=[CurvePoint(1.0, 3.0), CurvePoint(1.0, 4.0)])


class ElasticityTests(unittest.TestCase):
    def test_log_log_regression_recovers_known_elasticity(self) -> None:
        data = [(price, 10000 * price ** -1.5) for price in (80, 90, 100, 110, 120)]
        result = estimate_price_elasticity(data)
        self.assertAlmostEqual(float(result["elasticity"]), -1.5, places=10)
        self.assertAlmostEqual(float(result["r_squared"]), 1.0, places=10)

    def test_requires_distinct_positive_observations(self) -> None:
        with self.assertRaises(ValueError):
            estimate_price_elasticity([(100, 10), (100, 12)])
        with self.assertRaises(ValueError):
            estimate_price_elasticity([(0, 10), (100, 12)])


if __name__ == "__main__":
    unittest.main()
