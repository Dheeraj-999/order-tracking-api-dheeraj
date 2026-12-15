from decimal import Decimal

from tracking_api.models import OrderCreate


class OrderRepository:

    def __init__(self):
        self.orders = {}
        self.next_order_number = 1001

    def create(self, order: OrderCreate) -> dict:
        order_id = f"ORD-{self.next_order_number}"
        self.next_order_number += 1

        total = sum(
            item.qty * item.unit_price
            for item in order.items
        )

        order_record = {
            "order_id": order_id,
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
        return self.orders.get(order_id)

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
            return False

        if order["shipment_status"] == "IN_TRANSIT":
            raise ValueError("Cannot cancel an order already in transit")

        order["status"] = "CANCELLED"

        return True


order_repository = OrderRepository()