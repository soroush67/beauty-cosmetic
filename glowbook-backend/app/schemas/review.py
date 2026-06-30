from typing import Optional
from datetime import datetime
from pydantic import BaseModel, field_validator


class ReviewCreate(BaseModel):
    booking_id: int
    rating: float
    quality_rating: Optional[float] = None
    cleanliness_rating: Optional[float] = None
    professionalism_rating: Optional[float] = None
    value_rating: Optional[float] = None
    comment: Optional[str] = None

    @field_validator("rating", "quality_rating", "cleanliness_rating", "professionalism_rating", "value_rating", mode="before")
    @classmethod
    def rating_range(cls, v):
        if v is not None and not (1.0 <= v <= 5.0):
            raise ValueError("امتیاز باید بین ۱ تا ۵ باشد")
        return v


class ReviewOut(BaseModel):
    id: int
    booking_id: int
    provider_id: int
    author_id: int
    rating: float
    comment: Optional[str]
    provider_reply: Optional[str]
    is_visible: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ReviewReplyRequest(BaseModel):
    reply: str
