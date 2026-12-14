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
