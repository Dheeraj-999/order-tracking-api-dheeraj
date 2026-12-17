
# Generate a unique request ID for every incoming request.
import uuid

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
)

# Return a custom JSON response for duplicate webhook events.
from fastapi.responses import JSONResponse

# Import exceptions used for request validation.
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

# Import application models.
from tracking_api.models import OrderCreate, WebhookEvent

# Import repository and dependency functions.
from tracking_api.repository import OrderRepository
from tracking_api.dependencies import (
    get_order_repository,
    verify_api_key,
)

# Import application settings, including the webhook secret.
from tracking_api.config import settings

# Import custom domain exceptions.
from tracking_api.exceptions import (
    OrderNotFound,
    InvalidOrderState,
)

# Import centralized exception handlers.
from tracking_api.error_handlers import (
    order_not_found_handler,
    invalid_order_state_handler,
    validation_exception_handler,
    http_exception_handler,
    unexpected_exception_handler,
)

# Import HMAC signature verification function.
from tracking_api.webhook_security import verify_webhook_signature


# Create the main FastAPI application.
app = FastAPI()


# Register the custom handler for orders that do not exist.
app.add_exception_handler(
    OrderNotFound,
    order_not_found_handler
)

# Register the handler for invalid order state operations.
app.add_exception_handler(
    InvalidOrderState,
    invalid_order_state_handler
)

# Register the handler for Pydantic request validation errors.
app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler
)

# Register the handler for standard HTTP exceptions.
app.add_exception_handler(
    HTTPException,
    http_exception_handler
)

# Register a fallback handler for unexpected server errors.
app.add_exception_handler(
    Exception,
    unexpected_exception_handler
)


# Middleware runs for every incoming HTTP request.
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    # Generate a unique ID using six hexadecimal characters.
    request_id = f"req-{uuid.uuid4().hex[:6]}"

    # Store the ID so exception handlers can access it.
    request.state.request_id = request_id

    # Pass the request to the actual endpoint.
    response = await call_next(request)

    # Add the request ID to the outgoing response header.
    response.headers["X-Request-ID"] = request_id

    return response


# Create a router for order-related API endpoints.
# Every route under this router requires a valid X-API-Key.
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


# Public health endpoint to check whether the API is running.
@app.get("/health")
@app.get("/home")
def health_check():
    return {
        "status": "ok",
        "version": "0.1.0",
    }


# Create a new order and store it in the shared repository.
@router.post("/orders", status_code=201)
def create_order(
    order: OrderCreate,
    repository: OrderRepository = Depends(get_order_repository)
):
    return repository.create(order)


# Retrieve all orders with optional status filtering and pagination.
@router.get("/orders")
def get_orders(
    status: str | None = None,
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    repository: OrderRepository = Depends(get_order_repository)
):
    # Get the filtered and paginated orders.
    orders, total_count = repository.list(
        status=status,
        limit=limit,
        offset=offset
    )

    return {
        "total": total_count,
        "orders": orders
    }


# Cancel an existing order.
@router.delete("/orders/{order_id}")
def cancel_order(
    order_id: str,
    repository: OrderRepository = Depends(get_order_repository)
):
    # The repository checks whether cancellation is allowed.
    order = repository.cancel(order_id)

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id,
        "status": order["status"]
    }


# Retrieve the details of a specific order using its order ID.
@router.get("/orders/{order_id}")
def get_order(
    order_id: str,
    repository: OrderRepository = Depends(get_order_repository)
):
    return repository.get(order_id)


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


# Register the API-key-protected order routes.
app.include_router(router)

# Register the courier webhook routes.
app.include_router(webhook_router)
