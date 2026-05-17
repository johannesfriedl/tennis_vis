from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class BookingCreate(BaseModel):
    court_id: int = Field(gt=0)
    category_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=200)
    start: datetime
    end: datetime
    recurrence: Literal["none", "weekly"] = "none"
    recurrence_end: datetime | None = None

    @model_validator(mode="after")
    def validate_recurrence(self):
        if self.recurrence == "weekly" and self.recurrence_end is None:
            raise ValueError("Bitte Enddatum der Serie angeben.")
        if (
            self.recurrence == "weekly"
            and self.recurrence_end is not None
            and self.recurrence_end.date() < self.start.date()
        ):
            raise ValueError("Serien-Ende muss am oder nach dem Start liegen.")
        return self


class BookingUpdate(BaseModel):
    court_id: int = Field(gt=0)
    category_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=200)
    start: datetime
    end: datetime
    scope: Literal["single", "series"] = "single"


class FeedbackCreate(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    name: str | None = Field(default=None, max_length=120)
