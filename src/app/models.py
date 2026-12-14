"""Моделі даних сервісу."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

TITLE_MAX_LENGTH = 200
DESCRIPTION_MAX_LENGTH = 2000


class ItemStatus(str, Enum):
    new = "new"
    in_progress = "in_progress"
    done = "done"


class ItemCreate(BaseModel):
    title: str = Field(min_length=1, max_length=TITLE_MAX_LENGTH)
    description: str = Field(default="", max_length=DESCRIPTION_MAX_LENGTH)
    status: ItemStatus = ItemStatus.new


class Item(ItemCreate):
    id: int
    created_at: datetime


class ItemUpdate(BaseModel):
    """Поля, які можна змінити в записі. Передані змінюються, решта лишається."""

    title: str | None = Field(default=None, min_length=1, max_length=TITLE_MAX_LENGTH)
    description: str | None = Field(default=None, max_length=DESCRIPTION_MAX_LENGTH)
    status: ItemStatus | None = None
