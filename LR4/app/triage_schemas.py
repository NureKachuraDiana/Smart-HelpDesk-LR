
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TriageSuggestion(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
    )

    category: Literal["frontend", "backend", "account", "other"]
    priority: Literal["low", "medium", "high"]
    summary: str = Field(min_length=1, max_length=160)
