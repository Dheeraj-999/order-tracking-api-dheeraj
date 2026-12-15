
from fastapi import FastAPI, HTTPException, status
from tracking_api.models import OrderCreate
from tracking_api.repository import order_repository

app = FastAPI(
    title="Unified Order Tracking API",
    description="A unified API for tracking orders across multiple courier partners.",
    version="0.1.0"
)


@app.get("/health")
@app.get("/home")
def health_check():
    return {
        "status": "ok",
        "version": "0.1.0",
    }


@app.post("/v1/orders",status_code=status.HTTP_201_CREATED)
def create_order(order: OrderCreate):

    created_order = order_repository.create(order)
    return created_order


#get all orders with optional filtering by status and pagination
@app.get("/v1/orders")
def get_orders(
    status: str | None = None,
    limit: int = 10,
    offset: int = 0   #how many records to skip for pagination
):
    orders, total_count = order_repository.list(
        status=status,
        limit=limit,
        offset=offset
    )

    return {
        "total": total_count,
        "orders": orders
    }



@app.delete("/v1/orders/{order_id}")
def cancel_order(order_id: str):

    cancelled = order_repository.cancel(order_id)

    try:
            cancelled = order_repository.cancel(order_id)

            if not cancelled:
                raise HTTPException(
                    status_code=404,
                    detail="Order not found"
                )

    except ValueError as exc:
            raise HTTPException(
                status_code=409,
                detail=str(exc)
            )

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id
    }

#fetching order details by order_id
@app.get("/v1/orders/{order_id}")
def get_order(order_id: str):

    order = order_repository.get(order_id)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order