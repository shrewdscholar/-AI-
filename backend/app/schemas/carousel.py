from datetime import datetime

from pydantic import BaseModel


class CarouselImageOut(BaseModel):
    id: int
    url: str
    sort_order: int
    enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class CarouselReorderItem(BaseModel):
    id: int
    sort_order: int
