from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_serializer


class PropertyCreate(BaseModel):
    address: str
    type: str = Field(description="apartment | house | commercial")
    area: float = Field(gt=0)
    price: float = Field(gt=0)
    description: str | None = None
    agent_name: str
    district: str = ""


class PropertyOut(BaseModel):
    id: UUID
    address: str
    type: str
    area: float
    price: float
    status: str
    description: str | None
    agent_name: str
    district: str
    published_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}

    @field_serializer("area", "price")
    def _num(self, value: float) -> float:
        return float(value)
