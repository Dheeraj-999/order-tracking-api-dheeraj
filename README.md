# Project – Unified Order Tracking API

## M1 – Minimal FastAPI Service

### Overview

Created the initial FastAPI application for the Unified Order Tracking API. The service provides a basic health-check endpoint to verify that the application is running.

### Technologies Used

- Python
- FastAPI
- Uvicorn
- uv (dependency and project management)

### Implementation

- Initialized the Python project using `uv`.
- Installed FastAPI and Uvicorn.
- Created the `tracking_api` package.
- Created the FastAPI application in `main.py`.
- Implemented the `GET /health` endpoint.
- Configured application title, description, and version.
- Ran the application using Uvicorn with automatic reload.

### Health Check Endpoint

**Endpoint:** `GET /health`

**Response:**

```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

**HTTP Status:** `200 OK`

### Running the Application

```bash
uvicorn tracking_api.main:app --reload
```

### API

---

## M2 – Pydantic Models and Validation

### Overview

Implemented Pydantic models to validate incoming order data and enforce business rules before processing customer orders.

### Models Created

- `Address` – Validates customer address details.
- `OrderItem` – Validates product SKU, quantity and unit price.
- `OrderCreate` – Validates complete order information and payment details.

### Validation Implemented

- Customer name length validation.
- Indian mobile number format validation.
- Six-digit PIN code validation.
- Positive quantity with a maximum limit of 20.
- Positive unit price using Decimal.
- At least one item per order.
- Payment mode restricted to PREPAID or COD.
- COD amount must equal the calculated order total.
- PREPAID orders must not contain a COD amount.

### Custom Validation

Used Pydantic's `@model_validator(mode="after")` to implement cross-field payment validation.

### API Integration

- Connected `OrderCreate` to `POST /v1/orders`.
- Used FastAPI automatic request body validation.
- Invalid requests return HTTP 422 Unprocessable Entity.

### Concepts Learned

- Pydantic BaseModel.
- Field validation using `Field()`.
- Nested models.
- Decimal for monetary values.
- Literal types.
- Field validators vs model validators.
- Automatic request validation in FastAPI.

**Status:** M2 Completed

# Order Tracking API

A REST API built using **Python and FastAPI** to manage customer orders. This project covers request validation, order creation, retrieval, listing, cancellation, and in-memory data storage.

## M3 – CRUD Operations & In-Memory Repository

### Features

- Create a new order using POST.
- Retrieve an order by its ID.
- Retrieve all orders.
- Filter orders by status.
- Support pagination using `limit` and `offset`.
- Cancel an order using DELETE.
- Return appropriate HTTP errors for missing orders and invalid cancellation requests.
- Store order records in an in-memory Python dictionary.

### API Endpoints

| Method | Endpoint                | Description        |
| ------ | ----------------------- | ------------------ |
| POST   | `/v1/orders`            | Create an order    |
| GET    | `/v1/orders`            | Get all orders     |
| GET    | `/v1/orders/{order_id}` | Get an order by ID |
| DELETE | `/v1/orders/{order_id}` | Cancel an order    |

### Technologies

- Python
- FastAPI
- Pydantic
- Uvicorn
- uv

### Run Locally

```bash
uv sync
uv run uvicorn tracking_api.main:app --reload
```

Open Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

### Note

Order data is stored in memory. Data will be lost when the application restarts. Persistent database storage will be introduced in a later milestone.

---

# Order Tracking API

A REST API built using Python and FastAPI to manage customer orders.

## M4 – Settings, Dependency Injection & API Key Security

### Features

- Centralized configuration using Pydantic Settings.
- Environment variable and `.env` file support.
- API key authentication using the `X-API-Key` header.
- Support for multiple API keys.
- FastAPI dependency injection using `Depends`.
- Repository dependency injection.
- Router-level authentication for all `/v1` endpoints.
- Webhook secret verification dependency.
- Configurable courier request timeout.
- Protected configuration and secrets using `.gitignore`.

### Environment Configuration

Create a `.env` file in the project root:

```env
API_KEYS=["key-123","key-456"]
COURIER_TIMEOUT_SECONDS=10
WEBHOOK_SECRET=your-webhook-secret
```

### API Authentication

All `/v1` endpoints require a valid `X-API-Key` header.

| Request         | Expected response   |
| --------------- | ------------------- |
| Missing API key | 401 Unauthorized    |
| Invalid API key | 401 Unauthorized    |
| Valid API key   | Successful response |

### Technologies

- Python
- FastAPI
- Pydantic
- Pydantic Settings
- Uvicorn
- uv

### Run Locally

```bash
uv sync
uv run uvicorn tracking_api.main:app --reload
```

Swagger documentation:

`http://127.0.0.1:8000/docs`

### Security Note

Never commit `.env` or actual API keys and webhook secrets to GitHub. Use `.env.example` with placeholder values when sharing the project.

### Current Limitation

Configuration for courier timeout and webhook authentication is prepared for future courier integration and webhook implementation.

---

# M5 – Unified Error Handling

## Overview

Implemented centralized exception handling in the FastAPI Order Tracking API. All errors follow a consistent JSON response format with a unique request ID.

## Features

- **Custom Exceptions:** Created `OrderNotFound` and `InvalidOrderState` domain exceptions.
- **Request ID Middleware:** Generates a unique request ID for every incoming request.
- **Common Error Response:** Created a reusable function to generate standardized JSON error responses.
- **Custom Exception Handlers:** Handles order not found and invalid order state exceptions.
- **Validation Error Handling:** Converts Pydantic validation errors into a consistent response with field-level details.
- **HTTP Exception Handling:** Standardizes HTTP errors such as 401, 403, 404 and 409.
- **Unexpected Error Handling:** Handles unexpected exceptions and logs detailed stack traces on the server without exposing internal details to clients.

## Error Response Examples

### 1. Validation Error – 422

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": [
      {
        "field": "phone",
        "issue": "String should match pattern"
      }
    ],
    "request_id": "req-7f3a91"
  }
}
```

### 2. Order Not Found – 404

```json
{
  "error": {
    "code": "ORDER_NOT_FOUND",
    "message": "Order ORD-9999 not found",
    "request_id": "req-81bc02"
  }
}
```

### 3. Invalid Order State – 409

```json
{
  "error": {
    "code": "INVALID_ORDER_STATE",
    "message": "Cannot cancel an order already in transit",
    "request_id": "req-81bc02"
  }
}
```

### 4. Internal Server Error – 500

```json
{
  "error": {
    "code": "INTERNAL",
    "message": "Internal server error",
    "request_id": "req-c19d44"
  }
}
```

## Technologies Used

- Python
- FastAPI
- Pydantic
- Uvicorn
- UUID
- Python Logging

## Learning Outcomes

- Understanding custom domain exceptions.
- Implementing centralized exception handling.
- Understanding FastAPI exception handlers and middleware.
- Generating and tracking request IDs.
- Separating internal error logging from client-facing error responses.

---

# M6 – Async Courier Tracking with Partial Results

## Overview

Implemented asynchronous courier tracking to fetch shipment updates from multiple courier providers concurrently using Python `asyncio` and `httpx`.

## Features

- Fetch tracking information from multiple courier providers concurrently.
- Use `asyncio.gather()` with `return_exceptions=True` to handle individual courier failures.
- Apply a 2-second timeout per courier using `asyncio.wait_for()`.
- Limit concurrent requests using `asyncio.Semaphore`.
- Return successful tracking results and failed courier details separately.
- Indicate partial responses using the `partial` field and `X-Partial-Result` HTTP header.
- Reuse a shared `httpx.AsyncClient` through FastAPI lifespan management.

## Courier Providers

- Swiftkart
- Dashline
- Bluepost

_Note: Courier responses are simulated for this milestone._

## API Endpoint

`GET /v1/orders/{order_id}/tracking`

Requires a valid `X-API-Key` header.

## Sample Response

```json
{
  "order_id": "ORD-1001",
  "results": [
    {
      "courier": "swiftkart",
      "status": "IN_TRANSIT"
    },
    {
      "courier": "bluepost",
      "status": "DELIVERED"
    }
  ],
  "errors": [
    {
      "courier": "dashline",
      "reason": "timeout after 2.0s"
    }
  ],
  "partial": true
}
```

## Technologies

- Python
- FastAPI
- HTTPX
- Asyncio

## Key Concepts

Asynchronous programming, concurrent execution, timeout handling, semaphore-based concurrency control, exception handling, and partial-result responses.
