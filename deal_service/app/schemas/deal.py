from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_serializer


class DealCreate(BaseModel):
    property_id: UUID
    client_name: str = Field(examples=["Павел Р"])
    client_user_id: UUID | None = Field(default=None, description="ID пользователя из Users Service (клиент)")
    amount: float = Field(gt=0, examples=[6_500_000])
    commission_strategy: Literal["percent", "fixed"] = Field(
        description="percent — 3% от суммы; fixed — 50 000 ₽",
        examples=["percent"],
    )


class DealHistoryOut(BaseModel):
    id: UUID
    old_status: str
    new_status: str
    changed_at: datetime
    comment: str | None

    model_config = {"from_attributes": True}


class DealOut(BaseModel):
    id: UUID
    property_id: UUID
    property_address: str
    client_name: str
    client_user_id: UUID | None
    agent_name: str
    status: str
    amount: float
    commission: float
    commission_strategy: str
    created_at: datetime
    closed_at: datetime | None
    history: list[DealHistoryOut] = []

    model_config = {"from_attributes": True}

    @field_serializer("amount", "commission")
    def _num(self, value: float) -> float:
        return float(value)
