from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

MAX_ID = 9_223_372_036_854_775_807  # largest BIGINT, so huge ids give a 400 not a 500


class Status(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class TransferCreate(BaseModel):
    """Request body for POST /transfers."""

    model_config = ConfigDict(extra="forbid")

    customer_id: int = Field(alias="customerId", gt=0, le=MAX_ID)
    recipient_id: int = Field(alias="recipientId", gt=0, le=MAX_ID)
    amount: Decimal = Field(max_digits=12, decimal_places=2, allow_inf_nan=False)


class TransferOut(BaseModel):
    """Transfer as returned by the API. Money is returned as decimal strings (e.g. "103.00")."""

    id: int
    customer_id: int = Field(serialization_alias="customerId")
    recipient_id: int = Field(serialization_alias="recipientId")
    amount: Decimal
    fee: Decimal
    total: Decimal
    status: Status
    created_at: datetime = Field(serialization_alias="createdAt")
