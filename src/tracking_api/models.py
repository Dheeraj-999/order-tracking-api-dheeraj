from decimal import Decimal
from typing import Literal
from datetime import datetime
from pydantic import BaseModel, Field, model_validator

class Address(BaseModel):
    line1: str = Field(min_length=3, max_length=120)
    city: str = Field(min_length=2)
    pincode: str = Field(pattern=r"^[1-9][0-9]{5}$")


class OrderItem(BaseModel):
    sku: str
    qty: int = Field(gt=0, le=20)
    unit_price: Decimal = Field(gt=0, decimal_places=2)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=60)
    phone: str = Field(pattern=r"^[6-9][0-9]{9}$")
    address: Address
    items: list[OrderItem] = Field(min_length=1)
    payment_mode: Literal["PREPAID", "COD"]
    cod_amount: Decimal | None = None


    @model_validator(mode="after")
    def validate_payment(self):
        total = sum(
            item.qty * item.unit_price
            for item in self.items
        )

        if self.payment_mode == "COD":
            if self.cod_amount is None:
                raise ValueError("COD amount is required")

            if self.cod_amount != total:
                raise ValueError(
                    "COD amount must equal the order total"
                )

        if self.payment_mode == "PREPAID":
            if self.cod_amount is not None:
                raise ValueError(
                    "COD amount must be absent for PREPAID orders"
                )

        return self

class OrderResponse(BaseModel):
    order_id: str
    status: str
    total: Decimal

#M8 webhook event model to validate incoming webhook payloads from courier services
class WebhookEvent(BaseModel):
    # Unique ID of this webhook event.
    event_id: str = Field(min_length=1)

    # Airway Bill Number identifies the shipment.
    awb: str = Field(min_length=1)

    # Only these courier statuses are accepted.
    # Any unknown status will automatically produce HTTP 422.
    status: Literal[
        "IN_TRANSIT",
        "OUT_FOR_DELIVERY",
        "DELIVERED"
    ]

    # Date and time when the courier event occurred.
    occurred_at: datetime