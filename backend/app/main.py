"""FastAPI service for the deterministic bond-pricing workbench."""
from datetime import date
from pathlib import Path
from time import perf_counter
import base64
import binascii

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles

from .ccil_workbook import WorkbookFormatError, compare_ccil_workbook
from .elasticity import estimate_price_elasticity
from .market_data import CurvePoint, get_curve, import_curve, list_curves
from .pricing import price_bond, synthetic_examples
from .schemas import (BatchPriceRequest, BondTerms, CCILWorkbookInput, ElasticityRequest, MarketCurveInput,
                      PriceResponse, SyntheticExample)

app = FastAPI(
    title="Yubi Bond Pricing API",
    version="0.1.0",
    description="Deterministic fixed-coupon valuation with explicit market-curve snapshots, batch pricing, and separate demand analysis.",
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "bond-pricing-api"}


@app.get("/api/examples", response_model=list[SyntheticExample])
def get_examples() -> list[dict[str, object]]:
    return synthetic_examples(date.today())


@app.post("/api/price", response_model=PriceResponse)
def calculate_price(terms: BondTerms) -> PriceResponse:
    try:
        curve = get_curve(terms.market_curve_id) if terms.market_curve_id else None
        if terms.market_curve_id and curve is None:
            raise ValueError("Unknown market_curve_id; import or select an available market curve")
        return price_bond(terms, curve)
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/market-data/curves")
def get_market_curves() -> list[dict[str, object]]:
    """List the synthetic teaching curve and curves imported in this API process."""
    return [curve.to_dict() for curve in list_curves()]


@app.post("/api/market-data/curves/import")
def import_market_curve(payload: MarketCurveInput) -> dict[str, object]:
    """Import a timestamped curve snapshot; source and date are retained in results."""
    try:
        curve = import_curve(
            as_of_date=payload.as_of_date,
            currency=payload.currency,
            source=payload.source,
            points=[CurvePoint(p.tenor_years, p.zero_rate_pct) for p in payload.points],
        )
        return curve.to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/market-data/ccil/compare")
def compare_ccil_snapshot_workbook(payload: CCILWorkbookInput) -> dict[str, object]:
    """Analyze a manually supplied CCIL ZCYC Excel comparison; never fetch or persist it."""
    try:
        workbook_bytes = base64.b64decode(payload.data_base64, validate=True)
        if len(workbook_bytes) > 2_000_000:
            raise WorkbookFormatError("Workbook must be no larger than 2 MB.")
        return compare_ccil_workbook(workbook_bytes, payload.filename)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc) or "Invalid uploaded workbook.") from exc


@app.post("/api/price/batch")
def calculate_batch(payload: BatchPriceRequest) -> dict[str, object]:
    """Price a bounded set of instruments and report measured batch throughput."""
    started = perf_counter()
    priced = []
    try:
        for index, terms in enumerate(payload.items):
            curve = get_curve(terms.market_curve_id) if terms.market_curve_id else None
            if terms.market_curve_id and curve is None:
                raise ValueError(f"Item {index}: unknown market_curve_id")
            priced.append(price_bond(terms, curve).model_dump(mode="json"))
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    elapsed = perf_counter() - started
    return {
        "count": len(priced),
        "elapsed_ms": elapsed * 1000.0,
        "throughput_per_second": len(priced) / elapsed if elapsed > 0 else 0.0,
        "results": priced,
        "benchmark_note": "Observed on this request/runtime; not a hardware-independent performance guarantee.",
    }


@app.post("/api/benchmark")
def benchmark_pricing(terms: BondTerms, count: int = Query(default=2_000, ge=1, le=100_000)) -> dict[str, object]:
    """Measure local single-process throughput without returning a huge result array."""
    curve = get_curve(terms.market_curve_id) if terms.market_curve_id else None
    if terms.market_curve_id and curve is None:
        raise HTTPException(status_code=422, detail="Unknown market_curve_id")
    started = perf_counter()
    checksum = 0.0
    try:
        for _ in range(count):
            checksum += price_bond(terms, curve).clean_price
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    elapsed = perf_counter() - started
    return {
        "count": count,
        "elapsed_ms": elapsed * 1000.0,
        "throughput_per_second": count / elapsed if elapsed > 0 else 0.0,
        "checksum": checksum,
        "note": "Single-process local request timing; report hardware, runtime, instrument, schedule length, and warm-up when comparing results.",
    }


@app.post("/api/elasticity")
def calculate_elasticity(payload: ElasticityRequest) -> dict[str, object]:
    """Estimate a log-log price-demand slope from supplied observations."""
    try:
        estimate = estimate_price_elasticity([(p.price, p.quantity) for p in payload.observations])
        return {
            **estimate,
            "method": "OLS slope of ln(quantity) on ln(price)",
            "data_label": payload.data_label,
            "is_synthetic": payload.is_synthetic,
            "interpretation": "A 1% price increase is associated with approximately elasticity% quantity change in this sample; this is not causal unless the data design supports causality.",
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/elasticity/demo")
def demo_elasticity() -> dict[str, object]:
    """Return an exactly generated synthetic demand sample for UI demonstration."""
    observations = [(p, 12_000.0 * (p ** -1.4)) for p in (80.0, 90.0, 100.0, 110.0, 120.0, 130.0)]
    estimate = estimate_price_elasticity(observations)
    return {
        **estimate,
        "method": "OLS slope of ln(quantity) on ln(price)",
        "data_label": "Synthetic demonstration only",
        "is_synthetic": True,
        "interpretation": "Illustrative association only. This synthetic estimate is not calibrated to market demand and is not causal evidence.",
    }


# In the single-command release path, the built frontend is colocated at the project root.
# Local Vite development continues to serve the UI separately and proxy /api requests.
frontend_dist = Path(__file__).resolve().parents[2] / "dist"
if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
