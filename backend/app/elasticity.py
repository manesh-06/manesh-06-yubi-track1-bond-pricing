"""Demand elasticity utilities, kept separate from the deterministic cash-flow pricer."""
from __future__ import annotations
import math
from collections.abc import Sequence


def estimate_price_elasticity(observations: Sequence[tuple[float, float]]) -> dict[str, float | int]:
    """Estimate constant elasticity as OLS slope of ln(quantity) on ln(price)."""
    if len(observations) < 2:
        raise ValueError("At least two price/quantity observations are required")
    if any(not math.isfinite(p) or not math.isfinite(q) or p <= 0 or q <= 0 for p, q in observations):
        raise ValueError("Prices and quantities must be finite and strictly positive")
    xs = [math.log(p) for p, _ in observations]
    ys = [math.log(q) for _, q in observations]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    sxx = sum((x - mean_x) ** 2 for x in xs)
    if sxx <= 1e-15:
        raise ValueError("Price observations must contain at least two distinct values")
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = mean_y - slope * mean_x
    residual = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys))
    total = sum((y - mean_y) ** 2 for y in ys)
    r_squared = 1.0 if total <= 1e-15 and residual <= 1e-15 else (0.0 if total <= 1e-15 else 1.0 - residual / total)
    return {"elasticity": slope, "r_squared": r_squared, "observation_count": len(observations)}
