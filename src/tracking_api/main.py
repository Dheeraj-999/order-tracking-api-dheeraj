
# Generate a unique request ID for every incoming request.
import uuid
import time
import asyncio
import requests
import httpx
import logging
from tracking_api.logging_config import configure_logging
from contextlib import asynccontextmanager

# FastAPI components for creating routes, handling requests,
# validating headers, dependencies, and background tasks.
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
)

from fastapi.exceptions import RequestValidationError

# Return a custom JSON response for duplicate webhook events.
from fastapi.responses import JSONResponse

from pydantic import ValidationError

from tracking_api.courier_service import (
    get_all_courier_tracking,
    mock_courier_api,
)

from tracking_api.dependencies import (
    get_order_repository,
    verify_api_key,
)

# Import application settings, including the webhook secret.
from tracking_api.config import settings

from tracking_api.exceptions import OrderNotFound, InvalidOrderState

from tracking_api.error_handlers import (
    order_not_found_handler,
    invalid_order_state_handler,
    validation_exception_handler,
    http_exception_handler,
    unexpected_exception_handler,
)

# Import application models.
from tracking_api.models import OrderCreate, WebhookEvent

from tracking_api.repository import OrderRepository

# Import HMAC signature verification function.
from tracking_api.webhook_security import verify_webhook_signature

from tracking_api.request_context import request_id_context

# Shared asynchronous HTTP client
@asynccontextmanager
async def lifespan(app: FastAPI):
    transport = httpx.MockTransport(mock_courier_api)

    async with httpx.AsyncClient(transport=transport) as client:
        app.state.http_client = client
        yield


# Configure logging with request IDs.
configure_logging()

# Create FastAPI application.
app = FastAPI(lifespan=lifespan)

# Create logger for this application module.
logger = logging.getLogger(__name__)


# Register unified error handlers
app.add_exception_handler(OrderNotFound, order_not_found_handler)
app.add_exception_handler(InvalidOrderState, invalid_order_state_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, unexpected_exception_handler)


# Request ID middleware

# Request ID and processing time middleware
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    # Read the request ID sent by the client, or generate a new one.
    request_id = request.headers.get("X-Request-ID")

    if not request_id:
        request_id = f"req-{uuid.uuid4().hex[:6]}"

    # Store the request ID in request state and context variable.
    request.state.request_id = request_id
    request_id_token = request_id_context.set(request_id)

    # Start measuring request processing time.
    start_time = time.perf_counter()

    try:
        # Pass the request to the endpoint.
        response = await call_next(request)

        # Calculate processing time in milliseconds.
        process_time = (time.perf_counter() - start_time) * 1000

        # Add request ID and processing time to response headers.
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-ms"] = f"{process_time:.2f}"

        # Log request details with the current request ID.
        logger.info(
            "%s %s %s %dms",
            request.method,
            request.url.path,
            response.status_code,
            round(process_time)
        )

        return response

        return response

    finally:
        # Reset the context variable after the request finishes.
        request_id_context.reset(request_id_token)



# Protected API router
router = APIRouter(
    prefix="/v1",
    dependencies=[Depends(verify_api_key)]
)


# Create a separate router for courier webhooks.
# This router does not require the normal X-API-Key.
# Instead, courier requests are authenticated using HMAC signatures.
webhook_router = APIRouter(
    prefix="/v1/webhooks"
)


# Public health endpoint
@app.get("/health")
@app.get("/home")
def health_check():
    return {"status": "healthy"}

# Readiness endpoint to check whether the application is ready.
@app.get("/ready")
def readiness_check():
    return {"status": "ready"}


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


# Receive courier webhook events.
# Verify the signature, validate the payload, and schedule
# shipment status updates as background tasks.
@webhook_router.post("/courier", status_code=202)
async def receive_courier_webhook(
    request: Request,
    background_tasks: BackgroundTasks,

    # Read the HMAC signature sent by the courier.
    x_signature: str | None = Header(
        default=None,
        alias="X-Signature"
    ),

    # Get the same shared repository used by order endpoints.
    repository: OrderRepository = Depends(get_order_repository)
):
    # Read the exact raw request body.
    # HMAC verification must use these original bytes.
    raw_body = await request.body()

    # Reject the request if the signature header is missing.
    if not x_signature:
        raise HTTPException(
            status_code=401,
            detail="Missing webhook signature"
        )

    # Verify the signature using the configured shared secret.
    is_valid = verify_webhook_signature(
        raw_body,
        x_signature,
        settings.WEBHOOK_SECRET
    )

    # Reject the request if its signature is invalid.
    if not is_valid:
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook signature"
        )

    # Validate the incoming JSON using the WebhookEvent model.
    try:
        event = WebhookEvent.model_validate_json(raw_body)

    except ValidationError as exc:
        # Convert Pydantic errors into FastAPI validation errors.
        # This allows the M5 validation handler to format the response.
        raise RequestValidationError(
            exc.errors(),
            body=raw_body
        ) from exc

    # Check whether this event ID has already been processed.
    if event.event_id in repository.processed_event_ids:
        # Return an accepted response without processing it again.
        return JSONResponse(
            status_code=202,
            content={
                "accepted": True,
                "duplicate": True
            }
        )

    # Schedule the shipment update to run after the response.
    # The courier does not need to wait for the update to finish.
    background_tasks.add_task(
        repository.process_webhook_event,
        event
    )

    # Immediately acknowledge that the webhook was accepted.
    return {
        "accepted": True
    }


app.include_router(router)

# Register the courier webhook routes.
app.include_router(webhook_router)
