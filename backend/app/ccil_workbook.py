"""Parse user-supplied CCIL ZCYC comparison workbooks for manual analysis.

This module performs no network access and stores no source workbook. It expects the
public comparison layout: Maturity, newer date, older date, with zero-rate percentages.
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
import math
from statistics import median

from openpyxl import load_workbook


class WorkbookFormatError(ValueError):
    """Raised when an uploaded workbook is not a supported CCIL comparison file."""


def _header_date(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        text = value.strip()
        for pattern in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
            try:
                return datetime.strptime(text, pattern).date()
            except ValueError:
                continue
    raise WorkbookFormatError("The two comparison columns must have recognizable dates in their headers.")


def _numeric(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise WorkbookFormatError(f"{label} must be a numeric value in every populated row.")
    result = float(value)
    if not math.isfinite(result):
        raise WorkbookFormatError(f"{label} must be finite.")
    return result


def compare_ccil_workbook(content: bytes, filename: str) -> dict[str, object]:
    """Read an in-memory XLSX comparison and return summary plus two snapshots."""
    if not filename.lower().endswith(".xlsx"):
        raise WorkbookFormatError("Upload an .xlsx workbook downloaded manually from CCIL.")
    if not content or len(content) > 2_000_000:
        raise WorkbookFormatError("Workbook must be non-empty and no larger than 2 MB.")
    if not content.startswith(b"PK"):
        raise WorkbookFormatError("File is not a valid XLSX workbook.")

    try:
        workbook = load_workbook(BytesIO(content), data_only=True, read_only=True)
    except Exception as exc:
        raise WorkbookFormatError("Could not read this XLSX workbook.") from exc

    try:
        if not workbook.worksheets:
            raise WorkbookFormatError("Workbook has no worksheet.")
        sheet = workbook.worksheets[0]
        rows = sheet.iter_rows(values_only=True)
        header = next(rows, None)
        if not header or len(header) < 3 or str(header[0]).strip().lower() != "maturity":
            raise WorkbookFormatError("Expected columns: Maturity, newer date, older date.")
        left_date = _header_date(header[1])
        right_date = _header_date(header[2])
        if left_date == right_date:
            raise WorkbookFormatError("The workbook comparison columns must represent two different dates.")

        by_tenor: dict[float, tuple[float, float]] = {}
        for row_number, row in enumerate(rows, start=2):
            if not row or all(value is None for value in row[:3]):
                continue
            if len(row) < 3:
                raise WorkbookFormatError(f"Row {row_number} is missing a curve value.")
            tenor = _numeric(row[0], f"Maturity in row {row_number}")
            left_rate = _numeric(row[1], f"Rate in row {row_number}, column 2")
            right_rate = _numeric(row[2], f"Rate in row {row_number}, column 3")
            if tenor < 0 or tenor > 100:
                raise WorkbookFormatError(f"Maturity in row {row_number} must be between 0 and 100 years.")
            if not -99 < left_rate <= 100 or not -99 < right_rate <= 100:
                raise WorkbookFormatError(f"Rates in row {row_number} must be greater than -99% and at most 100%.")
            if tenor in by_tenor:
                raise WorkbookFormatError(f"Duplicate maturity {tenor:g} years in workbook.")
            by_tenor[tenor] = (left_rate, right_rate)
        if not 2 <= len(by_tenor) <= 200:
            raise WorkbookFormatError("A comparison must contain between 2 and 200 maturity rows.")
        ordered = sorted(by_tenor.items())
        if any(ordered[index][0] <= ordered[index - 1][0] for index in range(1, len(ordered))):
            raise WorkbookFormatError("Maturity tenors must be strictly increasing.")

        # Normalize the two columns by date, independent of their left/right ordering.
        if left_date < right_date:
            older_date, newer_date = left_date, right_date
            older_index, newer_index = 0, 1
        else:
            older_date, newer_date = right_date, left_date
            older_index, newer_index = 1, 0

        points: list[dict[str, float]] = []
        changes_bp: list[tuple[float, float]] = []
        older_points: list[dict[str, float]] = []
        newer_points: list[dict[str, float]] = []
        up = unchanged = down = 0
        for tenor, pair in ordered:
            older_rate = pair[older_index]
            newer_rate = pair[newer_index]
            change_bp = float((Decimal(str(newer_rate)) - Decimal(str(older_rate))) * Decimal(100))
            if change_bp > 0:
                up += 1
            elif change_bp < 0:
                down += 1
            else:
                unchanged += 1
            points.append({
                "tenor_years": tenor,
                "older_rate_pct": older_rate,
                "newer_rate_pct": newer_rate,
                "change_bp": change_bp,
            })
            changes_bp.append((tenor, change_bp))
            # The valuation curve importer requires strictly positive tenors.
            if tenor > 0:
                older_points.append({"tenor_years": tenor, "zero_rate_pct": older_rate})
                newer_points.append({"tenor_years": tenor, "zero_rate_pct": newer_rate})

        moves = [change for _, change in changes_bp]
        mean_bp = sum(moves) / len(moves)
        median_bp = float(median(moves))
        min_tenor, min_change = min(changes_bp, key=lambda item: item[1])
        max_tenor, max_change = max(changes_bp, key=lambda item: item[1])
        max_tenors = [tenor for tenor, change in changes_bp if change == max_change]
        min_tenors = [tenor for tenor, change in changes_bp if change == min_change]
        coverage_min, coverage_max = ordered[0][0], ordered[-1][0]
        if up > down:
            direction = "broadly_higher"
            plain_interpretation = (
                "Rates were higher at more tenors on the newer date. For an otherwise identical fixed-cash-flow bond, "
                "higher discount rates generally reduce present value, all else equal. The exact price change depends "
                "on the bond cash flows and discounting conventions."
            )
        elif down > up:
            direction = "broadly_lower"
            plain_interpretation = (
                "Rates were lower at more tenors on the newer date. For an otherwise identical fixed-cash-flow bond, "
                "lower discount rates generally increase present value, all else equal. The exact price change depends "
                "on the bond cash flows and discounting conventions."
            )
        else:
            direction = "mixed"
            plain_interpretation = (
                "The rate moves were mixed across tenors. A bond's price effect depends on where its future cash flows "
                "fall on the curve and on the pricing conventions."
            )
        max_location = (f"{len(max_tenors)} maturities from {max_tenors[0]:g} to {max_tenors[-1]:g} years"
                        if len(max_tenors) > 1 else f"{max_tenor:g} years")
        min_location = (f"{len(min_tenors)} maturities ({', '.join(f'{tenor:g}' for tenor in min_tenors)} years)"
                        if len(min_tenors) > 1 else f"{min_tenor:g} years")
        reasoning = (
            f"From {older_date:%d %b %Y} to {newer_date:%d %b %Y}, rates rose at {up} of {len(moves)} tenors, "
            f"were unchanged at {unchanged}, and fell at {down}. The median move was {median_bp:+.2f} bp and the "
            f"average was {mean_bp:+.2f} bp. The largest rise was {max_change:+.2f} bp at {max_location}; "
            f"the largest fall was {min_change:+.2f} bp at {min_location}. {plain_interpretation} "
            "These two snapshots show the direction and size of observed changes, not what caused them; no causal "
            "or forecast claim is inferred."
        )
        return {
            "currency": "INR",
            "source": "CCIL Zero Coupon Yield Curve (ZCYC), manually uploaded comparison workbook",
            "older_date": older_date.isoformat(),
            "newer_date": newer_date.isoformat(),
            "tenor_count": len(points),
            "tenor_min_years": coverage_min,
            "tenor_max_years": coverage_max,
            "summary": {
                "up_count": up,
                "unchanged_count": unchanged,
                "down_count": down,
                "mean_change_bp": round(mean_bp, 2),
                "median_change_bp": round(median_bp, 2),
                "min_change_bp": round(min_change, 2),
                "min_change_tenor_years": min_tenor,
                "max_change_bp": round(max_change, 2),
                "max_change_tenor_years": max_tenor,
                "direction": direction,
            },
            "reasoning": reasoning,
            "points": points,
            "snapshots": [
                {"as_of_date": older_date.isoformat(), "currency": "INR", "source": f"CCIL ZCYC manual workbook ({older_date.isoformat()})", "points": older_points},
                {"as_of_date": newer_date.isoformat(), "currency": "INR", "source": f"CCIL ZCYC manual workbook ({newer_date.isoformat()})", "points": newer_points},
            ],
            "data_note": "Uploaded workbook is analyzed in memory for this API process; it is not stored, and no CCIL website request is made.",
        }
    finally:
        workbook.close()
