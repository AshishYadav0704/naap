"""Request validation for the API."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from .db import STATUSES
from .nlu.lexicon import FIELDS, GARMENTS

Lang = Literal["hi", "en"]


def _check_garment(v: str) -> str:
    if v not in GARMENTS:
        raise ValueError(f"unknown garment '{v}'")
    return v


def _check_values(values: dict[str, float]) -> dict[str, float]:
    clean: dict[str, float] = {}
    for k, v in values.items():
        if k not in FIELDS:
            raise ValueError(f"unknown measurement '{k}'")
        if not 0 < float(v) < 200:
            raise ValueError(f"{k} must be between 0 and 200 inches")
        clean[k] = round(float(v), 3)
    return clean


class ParseRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    garment: str = "blouse"
    values: dict[str, float] = Field(default_factory=dict)
    last_field: str | None = None
    awaiting: str | None = None
    pending_save: bool = False
    customer_id: int | None = None
    expected: str | None = None
    language: Lang = "hi"

    _g = field_validator("garment")(lambda cls, v: v if v in GARMENTS else "blouse")

    @field_validator("values")
    @classmethod
    def _v(cls, v: dict[str, float]) -> dict[str, float]:
        return {k: float(x) for k, x in v.items() if k in FIELDS and 0 < float(x) < 200}


class AskRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    language: Lang = "hi"


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2400)
    language: str = "hi-IN"


class CustomerIn(BaseModel):
    id: int | None = None
    name: str | None = Field(None, max_length=80)
    spoken: str | None = Field(None, max_length=80)
    phone: str | None = Field(None, pattern=r"^\d{10}$")

    @model_validator(mode="after")
    def _need_identity(self):
        if not self.id and not (self.name or self.spoken or "").strip():
            raise ValueError("customer needs an id or a name")
        return self


class TranscriptLine(BaseModel):
    text: str = Field(max_length=1000)
    at: str | None = Field(None, max_length=40)
    engine: str | None = Field(None, max_length=40)


class OrderCreate(BaseModel):
    customer: CustomerIn
    garment: str
    measurements: dict[str, float]
    delivery_date: date | None = None
    price: float | None = Field(None, ge=0, le=1_000_000)
    advance: float | None = Field(None, ge=0, le=1_000_000)
    notes: str | None = Field(None, max_length=1000)
    transcript: list[TranscriptLine] = Field(default_factory=list, max_length=200)
    source: Literal["voice", "manual", "mixed"] = "voice"

    _g = field_validator("garment")(lambda cls, v: _check_garment(v))
    _m = field_validator("measurements")(lambda cls, v: _check_values(v))

    @model_validator(mode="after")
    def _sane(self):
        if not self.measurements:
            raise ValueError("at least one measurement is needed")
        if self.price is not None and self.advance is not None and self.advance > self.price:
            raise ValueError("advance cannot be more than the price")
        return self


class OrderUpdate(BaseModel):
    status: str | None = None
    delivery_date: date | None = None
    price: float | None = Field(None, ge=0, le=1_000_000)
    advance: float | None = Field(None, ge=0, le=1_000_000)
    notes: str | None = Field(None, max_length=1000)

    @field_validator("status")
    @classmethod
    def _s(cls, v: str | None) -> str | None:
        if v is not None and v not in STATUSES:
            raise ValueError(f"status must be one of {', '.join(STATUSES)}")
        return v
