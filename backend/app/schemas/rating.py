from datetime import datetime

from pydantic import BaseModel, Field


class RatingCreate(BaseModel):
    score: int = Field(..., ge=1, le=5)
    comment: str | None = Field(None, max_length=2000)


class RatingOut(BaseModel):
    id: int
    conversation_id: int
    user_id: int
    score: int
    comment: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
