from decimal import Decimal
import uuid
from fastapi import Request
from tracking_api.models import OrderCreate
from tracking_api.exceptions import OrderNotFound, InvalidOrderState

class OrderRepository:

    def __init__(self):
        self.orders = {}
        self.next_order_number = 1001
        # Store IDs of webhook events that have already been processed.
        self.processed_event_ids: set[str]= set()

    def create(self, order: OrderCreate) -> dict:
        order_id = f"ORD-{self.next_order_number}"
        self.next_order_number += 1
        # Generate a unique fake Air Waybill Number for this shipment.
        awb = f"FS{uuid.uuid4().hex[:9].upper()}"

        total = sum(
            item.qty * item.unit_price
            for item in order.items
        )

        order_record = {
            "order_id": order_id,
            "awb": awb,
            "status": "CREATED",
            "total": total,
            "customer_name": order.customer_name,
            "phone": order.phone,
            "address": order.address.model_dump(),
            "items": [
                item.model_dump()
                for item in order.items
            ],
            "payment_mode": order.payment_mode,
            "cod_amount": order.cod_amount,
            "shipment_status": None,
        }

        self.orders[order_id] = order_record

        return order_record

    def get(self, order_id: str) -> dict | None:
        order = self.orders.get(order_id)

        if order is None:
            raise OrderNotFound(order_id)

        return order

    def list(
        self,
        status: str | None = None,
        limit: int = 10,
        offset: int = 0,
    ) -> tuple[list[dict], int]:

        filtered_orders = list(self.orders.values())

        if status:
            filtered_orders = [
                order for order in filtered_orders
                if order["status"] == status
            ]

        total_count = len(filtered_orders)

        paginated_orders = filtered_orders[offset:offset + limit]

        return paginated_orders, total_count

    def cancel(self, order_id: str) -> bool:
        order = self.orders.get(order_id)

        if order is None:
            raise OrderNotFound(order_id)

        if order["shipment_status"] == "IN_TRANSIT":
            raise InvalidOrderState("Cannot cancel an order already in transit")

        order["status"] = "CANCELLED"

        return order


    def update_shipment_status(self, awb: str, new_status: str) -> dict:
    # Search all stored orders to find the matching AWB.
        for order in self.orders.values():

            # Check whether this order belongs to the incoming courier shipment.
            if order["awb"] == awb:

                # Update the shipment status received from the courier.
                order["shipment_status"] = new_status

                # Return the updated order.
                return order

        # If no order has this AWB, raise an error.
        raise OrderNotFound(awb)


    def process_webhook_event(self, event) -> bool:
        print("BACKGROUND TASK STARTED")
        print("Incoming event ID:", event.event_id)
        print("Incoming AWB:", event.awb)

        # Check whether the event was already processed.
        if event.event_id in self.processed_event_ids:
            print("DUPLICATE EVENT")
            return False

        try:
            # Update the shipment status.
            updated_order = self.update_shipment_status(
                event.awb,
                event.status
            )

            print("ORDER UPDATED SUCCESSFULLY")
            print("Updated order:", updated_order)

            # Mark the event as processed.
            self.processed_event_ids.add(event.event_id)

            return True

        except Exception as exc:
            print("BACKGROUND TASK FAILED:", repr(exc))
            raise

order_repository = OrderRepository()