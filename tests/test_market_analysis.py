"""Tests for sourced curve snapshots and the separate demand-analysis module."""
import unittest
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path
import sys

from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.elasticity import estimate_price_elasticity
from backend.app.ccil_workbook import WorkbookFormatError, compare_ccil_workbook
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


class CCILWorkbookTests(unittest.TestCase):
    @staticmethod
    def workbook_bytes(headers=("Maturity", "04/12/2026", "03/12/2026")) -> bytes:
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(headers)
        sheet.append([0.0, 5.52, 5.52])
        sheet.append([0.5, 5.89, 5.88])
        sheet.append([1.0, 6.18, 6.16])
        sheet.append([2.0, 6.58, 6.55])
        stream = BytesIO()
        workbook.save(stream)
        return stream.getvalue()

    def test_normalizes_dates_and_interprets_rates_as_percentage_points(self) -> None:
        result = compare_ccil_workbook(self.workbook_bytes(), "ZeroRatesComparison.xlsx")
        self.assertEqual(result["older_date"], "2026-12-03")
        self.assertEqual(result["newer_date"], "2026-12-04")
        self.assertEqual(result["tenor_count"], 4)
        self.assertEqual(result["summary"]["up_count"], 3)
        self.assertEqual(result["summary"]["unchanged_count"], 1)
        self.assertEqual(result["summary"]["down_count"], 0)
        self.assertEqual(result["summary"]["mean_change_bp"], 1.5)
        self.assertEqual(result["points"][2]["change_bp"], 2.0)
        self.assertEqual(result["snapshots"][0]["points"][0]["tenor_years"], 0.5)
        self.assertEqual(result["currency"], "INR")
        self.assertIn("not what caused them", result["reasoning"])

    def test_supports_oldest_date_in_first_column(self) -> None:
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(("Maturity", "03/12/2026", "04/12/2026"))
        sheet.append([0.0, 5.52, 5.52])
        sheet.append([0.5, 5.88, 5.89])
        sheet.append([1.0, 6.16, 6.18])
        sheet.append([2.0, 6.55, 6.58])
        stream = BytesIO()
        workbook.save(stream)
        data = stream.getvalue()
        result = compare_ccil_workbook(data, "comparison.xlsx")
        self.assertEqual(result["older_date"], "2026-12-03")
        self.assertEqual(result["newer_date"], "2026-12-04")
        self.assertEqual(result["summary"]["mean_change_bp"], 1.5)

    def test_rejects_non_ccil_layout_and_non_xlsx(self) -> None:
        with self.assertRaises(WorkbookFormatError):
            compare_ccil_workbook(b"not-xlsx", "rates.csv")
        workbook = Workbook()
        workbook.active.append(["Tenor", "rate one", "rate two"])
        stream = BytesIO()
        workbook.save(stream)
        with self.assertRaises(WorkbookFormatError):
            compare_ccil_workbook(stream.getvalue(), "comparison.xlsx")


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
