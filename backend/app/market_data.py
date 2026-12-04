"""Market data structures and curve interpolation for deterministic bond valuation.

The bundled curve is a synthetic teaching fixture. Real curves can be imported by the
operator from a sourced CSV snapshot; this module does not connect to a live provider.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
import hashlib
import json
import math


@dataclass(frozen=True)
class CurvePoint:
    tenor_years: float
    zero_rate_pct: float


@dataclass(frozen=True)
class MarketCurve:
    curve_id: str
    as_of_date: date
    currency: str
    source: str
    points: tuple[CurvePoint, ...]
    is_synthetic: bool
    imported_at: datetime

    def to_dict(self) -> dict[str, object]:
        return {
            "curve_id": self.curve_id,
            "as_of_date": self.as_of_date.isoformat(),
            "currency": self.currency,
            "source": self.source,
            "points": [
                {"tenor_years": p.tenor_years, "zero_rate_pct": p.zero_rate_pct}
                for p in self.points
            ],
            "is_synthetic": self.is_synthetic,
            "imported_at": self.imported_at.isoformat(),
        }

    def zero_rate(self, tenor_years: float) -> float:
        """Linearly interpolate zero rates; flat-extrapolate beyond supplied tenors."""
        if not math.isfinite(tenor_years) or tenor_years < 0:
            raise ValueError("Discount tenor must be finite and non-negative")
        pts = self.points
        if tenor_years <= pts[0].tenor_years:
            return pts[0].zero_rate_pct
        for left, right in zip(pts, pts[1:]):
            if tenor_years <= right.tenor_years:
                weight = (tenor_years - left.tenor_years) / (right.tenor_years - left.tenor_years)
                return left.zero_rate_pct + weight * (right.zero_rate_pct - left.zero_rate_pct)
        return pts[-1].zero_rate_pct


_CURVES: dict[str, MarketCurve] = {}


def synthetic_curve(as_of: date | None = None) -> MarketCurve:
    observed = as_of or date.today()
    return MarketCurve(
        curve_id="demo-synthetic-govt-curve",
        as_of_date=observed,
        currency="USD",
        source="Synthetic teaching fixture (not market data)",
        points=tuple(CurvePoint(t, r) for t, r in ((0.25, 3.65), (1.0, 3.55), (2.0, 3.60), (5.0, 3.85), (10.0, 4.10), (30.0, 4.25))),
        is_synthetic=True,
        imported_at=datetime.now(timezone.utc),
    )


def list_curves() -> list[MarketCurve]:
    demo = synthetic_curve()
    return [demo, *_CURVES.values()]


def get_curve(curve_id: str) -> MarketCurve | None:
    if curve_id == "demo-synthetic-govt-curve":
        return synthetic_curve()
    return _CURVES.get(curve_id)


def import_curve(*, as_of_date: date, currency: str, source: str, points: list[CurvePoint]) -> MarketCurve:
    normalized_currency = currency.strip().upper()
    clean_source = source.strip()
    if not normalized_currency or len(normalized_currency) > 8:
        raise ValueError("Currency is required and must be at most 8 characters")
    if not clean_source or len(clean_source) > 160:
        raise ValueError("Provide a market-data source label (max 160 characters)")
    if not 2 <= len(points) <= 200:
        raise ValueError("A curve must contain between 2 and 200 tenor/rate points")
    sorted_points = sorted(points, key=lambda p: p.tenor_years)
    previous = -1.0
    for point in sorted_points:
        if not math.isfinite(point.tenor_years) or point.tenor_years <= 0 or point.tenor_years <= previous:
            raise ValueError("Curve tenors must be finite, positive, and unique")
        if not math.isfinite(point.zero_rate_pct) or point.zero_rate_pct <= -99 or point.zero_rate_pct > 100:
            raise ValueError("Zero rates must be finite and greater than -99% and at most 100%")
        previous = point.tenor_years
    canonical = json.dumps({
        "as_of_date": as_of_date.isoformat(), "currency": normalized_currency,
        "source": clean_source,
        "points": [[p.tenor_years, p.zero_rate_pct] for p in sorted_points],
    }, sort_keys=True, separators=(",", ":"))
    curve_id = "curve-" + hashlib.sha256(canonical.encode()).hexdigest()[:16]
    curve = MarketCurve(curve_id, as_of_date, normalized_currency, clean_source,
                        tuple(sorted_points), False, datetime.now(timezone.utc))
    _CURVES[curve_id] = curve
    return curve
