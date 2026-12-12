from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class ModelInfo(BaseModel):
    name: str = Field(examples=["load-laayoune"])
    version: str = Field(examples=["3"])
    alias: str = Field(examples=["champion"])
    model_type: str = Field(examples=["flaml"])
    backtest_mape: float | None = Field(None, description="Walk-forward backtest MAPE (%)")
    train_end: str | None = None


class ForecastPoint(BaseModel):
    timestamp: datetime
    hour: int = Field(ge=0, le=23)
    value: float


class Peak(BaseModel):
    timestamp: datetime
    hour: int
    value: float


class ForecastResponse(BaseModel):
    series_id: str
    city: str
    zone: str
    unit: str = Field(description="kW or A (unit of the source series)")
    date: date
    model: ModelInfo
    weather_source: str = Field(description="history (stored observations) or open-meteo-forecast")
    forecast: list[ForecastPoint] = Field(min_length=24, max_length=24)
    peak: Peak
    generated_at: datetime


class SeriesModels(BaseModel):
    series_id: str
    city: str
    zone: str
    unit: str
    loaded: bool
    model: ModelInfo | None = None
    error: str | None = None
    first_date: date | None = Field(None, description="First day that can be forecast (enough load history)")
    last_date: date | None = Field(None, description="Last day that can be forecast: D+1, the day after "
                                   "the last observed load")


class ModelsResponse(BaseModel):
    alias: str
    loaded_at: str | None
    ready: bool
    series: list[SeriesModels]


class Health(BaseModel):
    status: str = "ok"
    version: str
    image: str = "dev"
    pod: str = ""


class Ready(BaseModel):
    ready: bool
    loaded: int
    expected: int
    errors: dict[str, str] = {}
