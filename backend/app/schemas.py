"""Request and response contracts for the bond-pricing API."""
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from .daycount import DayCount

Frequency = Literal[1, 2, 4, 12]


class BondTerms(BaseModel):
    face_value: Decimal = Field(gt=0, le=Decimal("1000000000"))
    annual_coupon_rate_pct: Decimal = Field(ge=0, le=100)
    valuation_date: date
    maturity_date: date
    yield_rate_pct: Decimal
    frequency: Frequency
    day_count: DayCount
    market_curve_id: str | None = None
    issue_date: date | None = None
    first_coupon_date: date | None = None

    @model_validator(mode="after")
    def validate_terms(self) -> "BondTerms":
        if self.maturity_date <= self.valuation_date:
            raise ValueError("Maturity date must be after valuation date")
        if (self.issue_date is None) != (self.first_coupon_date is None):
            raise ValueError("Issue date and first coupon date must be supplied together for a stub schedule")
        if self.issue_date is not None and self.first_coupon_date is not None:
            if self.issue_date > self.valuation_date:
                raise ValueError("Valuation date cannot be earlier than issue date")
            if not self.issue_date < self.first_coupon_date < self.maturity_date:
                raise ValueError("Stub schedule requires issue date < first coupon date < maturity date")
        if not self.yield_rate_pct.is_finite():
            raise ValueError("Yield must be finite")
        if self.yield_rate_pct <= Decimal("-99"):
            raise ValueError("Yield must be greater than -99% for stable discounting")
        # Nominal annual yield is compounded at the coupon frequency.
        if self.yield_rate_pct / Decimal(100) / self.frequency <= Decimal(-1):
            raise ValueError("Yield is too low for positive periodic discounting")
        return self


class CashFlowRow(BaseModel):
    accrual_start: date
    payment_date: date
    coupon_amount: float
    principal_amount: float
    total_cash_flow: float
    period_year_fraction: float
    discount_periods: float
    discount_factor: float
    present_value: float
    is_stub: bool = False


class SensitivityPoint(BaseModel):
    yield_rate_pct: float
    clean_price_per_100: float


class PriceResponse(BaseModel):
    face_value: float
    annual_coupon_rate_pct: float
    valuation_date: date
    maturity_date: date
    yield_rate_pct: float
    frequency: int
    day_count: str
    accrued_interest: float
    dirty_price: float
    clean_price: float
    clean_price_per_100: float
    coupon_cash_flow: float
    cash_flows: list[CashFlowRow]
    sensitivity: list[SensitivityPoint]
    formula: str
    discounting_basis: str = "flat_yield"
    market_curve_id: str | None = None
    market_curve_source: str | None = None
    market_curve_as_of_date: date | None = None


class CurvePointInput(BaseModel):
    tenor_years: float = Field(gt=0, le=100)
    zero_rate_pct: float = Field(gt=-99, le=100)


class MarketCurveInput(BaseModel):
    as_of_date: date
    currency: str = Field(min_length=3, max_length=8)
    source: str = Field(min_length=1, max_length=160)
    points: list[CurvePointInput] = Field(min_length=2, max_length=200)


class CCILWorkbookInput(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    data_base64: str = Field(min_length=1, max_length=2_800_000)


class DemandPoint(BaseModel):
    price: float = Field(gt=0)
    quantity: float = Field(gt=0)


class ElasticityRequest(BaseModel):
    observations: list[DemandPoint] = Field(min_length=2, max_length=10_000)
    data_label: str = Field(min_length=1, max_length=160)
    is_synthetic: bool = True


class BatchPriceRequest(BaseModel):
    items: list[BondTerms] = Field(min_length=1, max_length=10_000)


class SyntheticExample(BaseModel):
    id: str
    label: str
    description: str
    face_value: float
    annual_coupon_rate_pct: float
    maturity_date: date
    yield_rate_pct: float
    frequency: int
    day_count: str
