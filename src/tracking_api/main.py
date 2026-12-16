
import uuid
from fastapi import APIRouter, FastAPI, HTTPException, Query, Request, status
from uvicorn import lifespan
from tracking_api.error_handlers import build_error_response
from tracking_api.exceptions import OrderNotFound,InvalidOrderState
from tracking_api.models import OrderCreate
from fastapi import Depends
from contextlib import asynccontextmanager
from tracking_api.courier_service import (
    get_all_courier_tracking,
    mock_courier_api
)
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
    transport = httpx.MockTransport(mock_courier_api)

    async with httpx.AsyncClient(transport=transport) as client:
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


app.include_router(router)