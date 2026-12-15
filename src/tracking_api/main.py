
from fastapi import APIRouter, FastAPI, HTTPException, Query, status
from tracking_api.models import OrderCreate
from fastapi import Depends
from tracking_api.dependencies import get_order_repository
from tracking_api.repository import OrderRepository
from tracking_api.dependencies import verify_api_key

app = FastAPI()

router = APIRouter(
    prefix="/v1",
    dependencies=[Depends(verify_api_key)]
)


@app.get("/health")
@app.get("/home")
def health_check():
    return {
        "status": "ok",
        "version": "0.1.0",
    }

#fast api endpoint to create a new order using dependency injection to get the order repository instance
@router.post("/orders", status_code=201)
def create_order(
    order: OrderCreate,
    repository: OrderRepository = Depends(get_order_repository)
):
    return repository.create(order)

#get all orders with optional filtering by status and pagination
@router.get("/orders")
def get_orders(
    status: str | None = None,
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),  #how many records to skip for pagination,
    repository: OrderRepository = Depends(get_order_repository)
):
    orders, total_count = repository.list(
        status=status,
        limit=limit,
        offset=offset
    )

    return {
        "total": total_count,
        "orders": orders
    }



@router.delete("/orders/{order_id}")
def cancel_order(order_id: str,
                 repository: OrderRepository = Depends(get_order_repository)):


    try:
            cancelled = repository.cancel(order_id)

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
@router.get("/orders/{order_id}")
def get_order(order_id: str,
              repository: OrderRepository = Depends(get_order_repository)):

    order = repository.get(order_id)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order

app.include_router(router)