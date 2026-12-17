
import uuid
import time
import asyncio
import requests
from fastapi import APIRouter, FastAPI, HTTPException, Query, Request, status
from uvicorn import lifespan
from tracking_api.error_handlers import build_error_response
from tracking_api.exceptions import OrderNotFound,InvalidOrderState
from tracking_api.models import OrderCreate
from fastapi import Depends
from contextlib import asynccontextmanager
from tracking_api.courier_service import get_all_courier_tracking
import httpx
from fastapi import Response
from tracking_api.courier_service import get_all_courier_tracking
from tracking_api.dependencies import get_order_repository
from tracking_api.repository import OrderRepository
from tracking_api.dependencies import verify_api_key
from fastapi.exceptions import RequestValidationError
from tracking_api.error_handlers import (
    order_not_found_handler,
    invalid_order_state_handler,
    validation_exception_handler,
    http_exception_handler,
    unexpected_exception_handler,
)


#creates one shared asynchronous HTTP client when FastAPI starts...
@asynccontextmanager
async def lifespan(app: FastAPI):

    async with httpx.AsyncClient() as client:
        app.state.http_client = client
        yield

app = FastAPI(lifespan=lifespan)

#FastAPI knows which handler to use for each exception.
app.add_exception_handler(OrderNotFound, order_not_found_handler)
app.add_exception_handler(InvalidOrderState, invalid_order_state_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, unexpected_exception_handler)



#tells fastapi to use the build_error_response function to handle OrderNotFound exceptions and return a structured error response with a 404 status code.
#registered FastAPI handler for OrderNotFound
@app.exception_handler(OrderNotFound)
async def order_not_found_handler(request: Request, exc: OrderNotFound):
    return build_error_response(
        request=request,
        code="ORDER_NOT_FOUND",
        message=str(exc),
        status_code=404
    )

#every incoming request gets a unique ID, which we can include in error responses and logs.
@app.middleware("http")
async def add_request_id(request: Request, call_next): #passes the request to api endpoints
    request_id = f"req-{uuid.uuid4().hex[:6]}"

    request.state.request_id = request_id #This stores the ID inside the current request.

    response = await call_next(request) #forwards the request to the next step
    response.headers["X-Request-ID"] = request_id

    return response

router = APIRouter(
    prefix="/v1",
    dependencies=[Depends(verify_api_key)]
)

#home page with no authenticstion required
@app.get("/health")
@app.get("/home")
def health_check():
    return {
        ## A lightweight endpoint used to measure server responsiveness.
        "status": "healthy"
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


    order = repository.cancel(order_id)

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id,
        "status": order["status"]
    }


#fetching order details by order_id
@router.get("/orders/{order_id}")
def get_order(order_id: str,
              repository: OrderRepository = Depends(get_order_repository)):

    return repository.get(order_id)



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


#the blocking problem we want to demonstrate.
@router.get("/benchmark/sync/{order_id}")
async def benchmark_sync(order_id: str):
    # Record the starting time to measure the API call duration.
    start_time = time.perf_counter()

    # Build the fake courier API URL.
    url = f"http://127.0.0.1:9000/swiftkart/tracking/{order_id}"

    # Make a synchronous HTTP request.
    # IMPORTANT: requests.get() blocks the event loop until it finishes.
    courier_response = requests.get(url, timeout=5) #send to port 9000, syn function

    # Raise an error if the courier returns an unsuccessful status code.
    courier_response.raise_for_status()

    # Calculate how much time the courier request took.
    elapsed_time = time.perf_counter() - start_time

    # Return the courier data and time taken.
    return {
        "method": "synchronous requests",
        "courier_data": courier_response.json(),
        "elapsed_seconds": round(elapsed_time, 3)
    }


# method for using asyncio.to_thread to run the blocking requests.get() in a separate thread, preventing it from blocking the event loop.
@router.get("/benchmark/thread/{order_id}")
async def benchmark_thread(order_id: str):
    # Record the starting time.
    start_time = time.perf_counter()

    # Build the fake SwiftKart API URL.
    url = f"http://127.0.0.1:9000/swiftkart/tracking/{order_id}"

    # Run the synchronous requests.get() in a separate thread.
    # This prevents the blocking operation from blocking our event loop.
    courier_response = await asyncio.to_thread(
        requests.get,
        url,
        timeout=5
    )

    # Raise an error if the courier returns an unsuccessful response.
    courier_response.raise_for_status()

    # Calculate the total time taken.
    elapsed_time = time.perf_counter() - start_time

    # Return the courier response and execution time.
    return {
        "method": "requests with asyncio.to_thread",
        "courier_data": courier_response.json(),
        "elapsed_seconds": round(elapsed_time, 3)
    }


#
@router.get("/benchmark/async/{order_id}")
async def benchmark_async(order_id: str, request: Request):
    # Record the starting time.
    start_time = time.perf_counter()

    # Build the fake SwiftKart API URL.
    url = f"http://127.0.0.1:9000/swiftkart/tracking/{order_id}"

    # Get the shared HTTPX client created in the application lifespan.
    client = request.app.state.http_client

    # Make a native asynchronous HTTP request.
    # Unlike requests.get(), this does not block the event loop while waiting.
    courier_response = await client.get(url, timeout=5.0)

    # Raise an error if the courier returns an unsuccessful response.
    courier_response.raise_for_status()

    # Calculate the total time taken.
    elapsed_time = time.perf_counter() - start_time

    # Return the courier response and execution time.
    return {
        "method": "httpx.AsyncClient",
        "courier_data": courier_response.json(),
        "elapsed_seconds": round(elapsed_time, 3)
    }


app.include_router(router)