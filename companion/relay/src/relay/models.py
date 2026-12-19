"""Request and response bodies (see companion/API.md)."""

from __future__ import annotations

import time

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_RESET_AHEAD = 8 * 24 * 3600  # a 7-day window plus slack
MAX_CLOCK_SKEW = 10 * 60


class UsagePayload(BaseModel):
    """What a reader POSTs."""

    model_config = ConfigDict(extra="forbid")

    five_hour: float = Field(ge=0, le=100)
    five_hour_resets_at: int | None = Field(default=None, ge=0)
    seven_day: float = Field(ge=0, le=100)
    seven_day_resets_at: int | None = Field(default=None, ge=0)
    read_at: int = Field(ge=0)

    @model_validator(mode="after")
    def times_are_sensible(self) -> "UsagePayload":
        now = time.time()
        if self.read_at > now + MAX_CLOCK_SKEW:
            raise ValueError("read_at is in the future")
        for name in ("five_hour_resets_at", "seven_day_resets_at"):
            value = getattr(self, name)
            if value is not None and value > now + MAX_RESET_AHEAD:
                raise ValueError(f"{name} is too far in the future")
        return self


class UsageRecord(UsagePayload):
    """What a board GETs: the payload plus when the relay received it."""

    model_config = ConfigDict(extra="ignore")

    updated_at: int = Field(ge=0)

    @model_validator(mode="after")
    def times_are_sensible(self) -> "UsageRecord":  # stored data: skip the freshness checks
        return self
