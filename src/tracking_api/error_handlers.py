from fastapi import Request
from fastapi.responses import JSONResponse
from tracking_api.exceptions import OrderNotFound, InvalidOrderState
from fastapi.exceptions import RequestValidationError
import logging
from fastapi import HTTPException

logger = logging.getLogger(__name__)

def build_error_response(
    request: Request,
    code: str,
    message: str,
    status_code: int,
    details: list | None = None
):
    request_id = request.state.request_id

    error = {
        "code": code,
        "message": message,
        "request_id": request_id
    }

    if details is not None:
        error["details"] = details

    return JSONResponse(
        status_code=status_code,
        content={"error": error},
        headers={"X-Request-ID": request_id}
    )

async def order_not_found_handler(request: Request, exc: OrderNotFound):
    return build_error_response(
        request=request,
        code="ORDER_NOT_FOUND",
        message=str(exc),
        status_code=404
    )


async def invalid_order_state_handler(request: Request, exc: InvalidOrderState):
    return build_error_response(
        request=request,
        code="INVALID_ORDER_STATE",
        message=str(exc),
        status_code=409
    )


#for handling validation errors and returning a structured error response with a 422 status code.
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    details = []

    for error in exc.errors():
        location = error.get("loc", ())

        field = ".".join(
            str(part)
            for part in location
            if part not in ("body", "query", "path", "header")
        )

        details.append({
            "field": field,
            "issue": error.get("msg", "Invalid value")
        })

    return build_error_response(
        request=request,
        code="VALIDATION_ERROR",
        message="Request validation failed",
        status_code=422,
        details=details
    )

#for handling unexpected exceptions and returning a structured error response with a 500 status code.
async def unexpected_exception_handler(request: Request, exc: Exception):
    request_id = request.state.request_id

    logger.exception(
        "Unexpected error occurred. Request ID: %s",
        request_id
    )

    return build_error_response(
        request=request,
        code="INTERNAL",
        message="Internal server error",
        status_code=500
    )

#for handling HTTP exceptions and returning a structured error response with the appropriate status code.
async def http_exception_handler(request: Request, exc: HTTPException):
    status_codes = {
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT"
    }

    code = status_codes.get(exc.status_code, "HTTP_ERROR")

    message = exc.detail if isinstance(exc.detail, str) else "Request failed"

    return build_error_response(
        request=request,
        code=code,
        message=message,
        status_code=exc.status_code
    )