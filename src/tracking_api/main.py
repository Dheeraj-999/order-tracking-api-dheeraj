
import uuid
import time
import asyncio
import requests
import httpx

from contextlib import asynccontextmanager

from fastapi import (
    APIRouter,
    FastAPI,
    HTTPException,
    Query,
    Request,
    Response,
    Depends,
)

from fastapi.exceptions import RequestValidationError

from tracking_api.courier_service import (
    get_all_courier_tracking,
    mock_courier_api,
)

from tracking_api.dependencies import (
    get_order_repository,
    verify_api_key,
)

from tracking_api.error_handlers import (
    order_not_found_handler,
    invalid_order_state_handler,
    validation_exception_handler,
    http_exception_handler,
    unexpected_exception_handler,
)

from tracking_api.exceptions import OrderNotFound, InvalidOrderState
from tracking_api.models import OrderCreate
from tracking_api.repository import OrderRepository


# Shared asynchronous HTTP client
@asynccontextmanager
async def lifespan(app: FastAPI):
    transport = httpx.MockTransport(mock_courier_api)

    async with httpx.AsyncClient(transport=transport) as client:
        app.state.http_client = client
        yield


app = FastAPI(lifespan=lifespan)


# Register unified error handlers
app.add_exception_handler(OrderNotFound, order_not_found_handler)
app.add_exception_handler(InvalidOrderState, invalid_order_state_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, unexpected_exception_handler)


# Request ID middleware
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = f"req-{uuid.uuid4().hex[:6]}"
    request.state.request_id = request_id

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id

    return response


# Protected API router
router = APIRouter(
    prefix="/v1",
    dependencies=[Depends(verify_api_key)]
)


# Public health endpoint
@app.get("/health")
@app.get("/home")
def health_check():
    return {"status": "healthy"}


# Create order
@router.post("/orders", status_code=201)
def create_order(
    order: OrderCreate,
    repository: OrderRepository = Depends(get_order_repository)
):
    return repository.create(order)


# Get all orders
@router.get("/orders")
def get_orders(
    status: str | None = None,
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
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


# Cancel order
@router.delete("/orders/{order_id}")
def cancel_order(
    order_id: str,
    repository: OrderRepository = Depends(get_order_repository)
):
    order = repository.cancel(order_id)

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id,
        "status": order["status"]
    }


# Get order by ID
@router.get("/orders/{order_id}")
def get_order(
    order_id: str,
    repository: OrderRepository = Depends(get_order_repository)
):
    return repository.get(order_id)


# M6: Async tracking from multiple couriers
@router.get("/orders/{order_id}/tracking")
async def get_order_tracking(
    order_id: str,
    request: Request,
    response: Response,
    repository: OrderRepository = Depends(get_order_repository)
):
    repository.get(order_id)

    client = request.app.state.http_client

    tracking_data = await get_all_courier_tracking(
        client,
        order_id
    )

    if tracking_data["partial"]:
        response.headers["X-Partial-Result"] = "true"

    return tracking_data


# M7: Synchronous blocking request
@router.get("/benchmark/sync/{order_id}")
async def benchmark_sync(order_id: str):
    start_time = time.perf_counter()

    url = f"http://127.0.0.1:9000/swiftkart/tracking/{order_id}"

    courier_response = requests.get(url, timeout=5)
    courier_response.raise_for_status()

    elapsed_time = time.perf_counter() - start_time

    return {
        "method": "synchronous requests",
        "courier_data": courier_response.json(),
        "elapsed_seconds": round(elapsed_time, 3)
    }


# M7: Blocking request moved to a separate thread
@router.get("/benchmark/thread/{order_id}")
async def benchmark_thread(order_id: str):
    start_time = time.perf_counter()

    url = f"http://127.0.0.1:9000/swiftkart/tracking/{order_id}"

    courier_response = await asyncio.to_thread(
        requests.get,
        url,
        timeout=5
    )

    courier_response.raise_for_status()

    elapsed_time = time.perf_counter() - start_time

    return {
        "method": "requests with asyncio.to_thread",
        "courier_data": courier_response.json(),
        "elapsed_seconds": round(elapsed_time, 3)
    }


# M7: Native asynchronous HTTP request
@router.get("/benchmark/async/{order_id}")
async def benchmark_async(
    order_id: str,
    request: Request
):
    start_time = time.perf_counter()

    url = f"http://127.0.0.1:9000/swiftkart/tracking/{order_id}"

    client = request.app.state.http_client

    courier_response = await client.get(url, timeout=5.0)
    courier_response.raise_for_status()

    elapsed_time = time.perf_counter() - start_time

    return {
        "method": "httpx.AsyncClient",
        "courier_data": courier_response.json(),
        "elapsed_seconds": round(elapsed_time, 3)
    }


app.include_router(router)
