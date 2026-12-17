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

---

# Order Tracking API – M7: Fake Couriers & Blocking Trap

## Overview

M7 demonstrates the difference between synchronous blocking HTTP requests, running blocking requests in a separate thread, and native asynchronous HTTP requests.

We use a fake courier server to simulate external courier APIs and benchmark how each approach affects the responsiveness of our main FastAPI application.

## Technologies Used

- Python
- FastAPI
- HTTPX
- Requests
- asyncio
- asyncio.to_thread()
- Uvicorn

## Project Structure

```text
order-tracking-api-dheeraj/
│
├── fake_couriers/
│   ├── __init__.py
│   └── app.py
│
├── src/
│   └── tracking_api/
│       ├── main.py
│       └── ...
│
├── benchmark_m7.py
├── .env
├── .env.example
└── README.md
```

## 1. Fake Courier Server

The fake courier server simulates three external courier services:

- SwiftKart
- DashLine
- BluePost

Each courier endpoint returns tracking information after a configurable delay.

### Environment variables

```powershell
# Set the simulated courier response delay to 0.6 seconds.
$env:COURIER_DELAY_SECONDS="0.6"

# Set failure probability to zero for successful benchmark runs.
$env:COURIER_FAILURE_RATE="0.0"
```

### Run the fake courier server

Open Terminal 1:

```powershell
# Start the fake courier server on port 9000.
uv run uvicorn fake_couriers.app:app --reload --port 9000
```

Swagger URL:

`http://127.0.0.1:9000/docs`

Health endpoint:

`http://127.0.0.1:9000/health`

Example tracking endpoint:

`http://127.0.0.1:9000/swiftkart/tracking/ORD-1001`

## 2. Main FastAPI Server

Open Terminal 2:

```powershell
# Start the main Order Tracking API on port 8000.
uv run uvicorn tracking_api.main:app --reload
```

Swagger URL:

`http://127.0.0.1:8000/docs`

Health endpoint:

`http://127.0.0.1:8000/health`

The main API communicates with the fake courier server running on port 9000.

## 3. Benchmark Execution

The benchmark script sends 20 tracking requests concurrently and monitors the `/health` endpoint while those requests are running.

It compares three approaches:

### A. Synchronous Requests

Endpoint:

`GET /v1/benchmark/sync/{order_id}`

Uses `requests.get()` directly inside an `async def` route.

The synchronous request blocks the event loop until the HTTP response arrives.

### B. Requests with asyncio.to_thread()

Endpoint:

`GET /v1/benchmark/thread/{order_id}`

Uses `asyncio.to_thread()` to execute the blocking `requests.get()` call in a separate worker thread.

This prevents the blocking HTTP operation from blocking the event loop.

### C. HTTPX AsyncClient

Endpoint:

`GET /v1/benchmark/async/{order_id}`

Uses the shared `httpx.AsyncClient` created in the application's lifespan.

This performs native asynchronous HTTP I/O without blocking the event loop while waiting for the network response.

## 4. Run the Benchmark

Before running the benchmark, make sure:

1. The fake courier server is running on port 9000.
2. The main FastAPI server is running on port 8000.
3. A valid API key is configured in `benchmark_m7.py` for the protected `/v1` endpoints.

Open Terminal 3:

```powershell
# Run all three benchmark approaches.
uv run python benchmark_m7.py
```

The script automatically tests:

- Sync approach
- Thread approach
- Async approach

For each approach, it displays:

- Number of tracking requests
- Total execution time
- Number of successful health samples
- Health endpoint P95 latency

## 5. Benchmark Results

Observed results from my local machine:

| Metric            |               Sync |    Thread |     Async |
| ----------------- | -----------------: | --------: | --------: |
| Tracking requests |                 20 |        20 |        20 |
| Total time        |         12.585 sec | 0.662 sec | 0.702 sec |
| Health samples    |                  2 |        23 |        23 |
| Health P95        | Not enough samples |  36.06 ms |  40.36 ms |

_Note: Benchmark results depend on machine performance, system load, and scheduling. These are observed results, not fixed expected values._

## 6. Key Observations

1. Synchronous requests block the event loop, causing the 20 tracking requests to take approximately 12.585 seconds.
2. `asyncio.to_thread()` moves blocking work to a worker thread, allowing the event loop to remain responsive.
3. `httpx.AsyncClient` performs native asynchronous network I/O.
4. Both Thread and Async approaches complete the 20 tracking requests in approximately 0.7 seconds.
5. Health P95 measures the 95th percentile response latency of successful health measurements.
6. The Sync run collected only two successful health samples, so a meaningful P95 could not be calculated.

## 7. Conclusion

M7 demonstrates why blocking I/O should not be performed directly inside an asynchronous FastAPI route.

Using `asyncio.to_thread()` is useful when working with blocking libraries such as `requests`.

Using `httpx.AsyncClient` is preferable when an asynchronous HTTP client is available because it supports native asynchronous network I/O.

This helps keep the event loop responsive while multiple requests are being processed.

---

## M8 – Signed Webhooks & Background Processing

### Overview

Implemented a secure courier webhook integration that receives shipment status updates, verifies webhook authenticity using HMAC-SHA256, and processes valid events asynchronously using FastAPI BackgroundTasks.

### Features Implemented

1. **Webhook Endpoint**
   - Created `POST /v1/webhooks/courier` to receive courier shipment updates.
   - Accepts event ID, AWB, shipment status, and event timestamp.

2. **HMAC-SHA256 Signature Verification**
   - Verifies incoming webhook requests using the `WEBHOOK_SECRET` stored in environment variables.
   - Generates the expected signature using the raw request body.
   - Uses `hmac.compare_digest()` for secure signature comparison.
   - Rejects requests with missing or invalid signatures.

3. **Webhook Data Validation**
   - Created a Pydantic `WebhookEvent` model.
   - Validates event ID, AWB, shipment status, and timestamp.
   - Supports shipment statuses:
     - `IN_TRANSIT`
     - `OUT_FOR_DELIVERY`
     - `DELIVERED`

4. **Background Processing**
   - Uses FastAPI `BackgroundTasks` to process valid webhook events.
   - Returns HTTP `202 Accepted` without waiting for background processing to finish.
   - Updates the order's `shipment_status` using its AWB.

5. **Duplicate Event Prevention**
   - Maintains a set of processed event IDs.
   - Ignores events that have already been processed.
   - Prevents duplicate shipment status updates.

### Configuration

Add the following variable to your `.env` file:

```env
WEBHOOK_SECRET=your-webhook-secret
```

Keep the actual secret private. Do not commit `.env` to GitHub.

### API Endpoint

**POST `/v1/webhooks/courier`**

Headers:

```text
X-Signature: sha256=<generated-signature>
Content-Type: application/json
```

Sample request body:

```json
{
  "event_id": "EVENT-105",
  "awb": "FS714967523",
  "status": "IN_TRANSIT",
  "occurred_at": "2026-12-17T19:00:00Z"
}
```

Use an AWB belonging to an existing order.

### Running the Application

Start the FastAPI server:

```powershell
uv run uvicorn tracking_api.main:app --reload --port 8000
```

Open Swagger UI:

```text
http://127.0.0.1:8000/docs
```

### Testing

Run the webhook helper script to generate the HMAC signature and send the sample webhook:

```powershell
uv run python src/tracking_api/generate_signature.py
```

The AWB in the helper's payload must match an existing order. The generated signature must correspond to the exact request body.

**Expected successful response:**

HTTP `202 Accepted`

```json
{
  "accepted": true
}
```

**Duplicate event response:**

```json
{
  "accepted": true,
  "duplicate": true
}
```

**Other expected responses:**

| Scenario             | HTTP Status |
| -------------------- | ----------: |
| Missing signature    |         401 |
| Invalid signature    |         401 |
| Invalid webhook data |         422 |
| Successful webhook   |         202 |

### Verify Shipment Update

After sending a valid webhook, call:

**GET `/v1/orders/{order_id}`**

Expected field in the response:

```json
{
  "shipment_status": "IN_TRANSIT"
}
```

### Key Concepts Learned

- HMAC-SHA256 Authentication
- Secure Webhook Signature Verification
- FastAPI BackgroundTasks
- Pydantic Data Validation
- Duplicate Event Handling
- Asynchronous Background Processing

---

# M10 – Request Logging and Docker Containerization

## Overview

In this milestone, we implemented request logging, request ID tracking, request processing time measurement, a readiness endpoint, and Docker containerization.

The application can now run inside a Docker container instead of depending only on the local Python environment.

## Features Implemented

- Request ID generation and tracking using `ContextVar`.
- Request ID included in application logs.
- `X-Request-ID` response header.
- `X-Process-Time-ms` response header.
- `/ready` readiness endpoint.
- Dockerfile for containerizing the FastAPI application.
- Non-root user for improved container security.
- Docker image creation and container execution.

## 1. Run the Application Locally

Start the application using:

```powershell
uv run uvicorn tracking_api.main:app --reload --port 8000
```

Open Swagger UI:

```text
http://localhost:8000/docs
```

Readiness endpoint:

```text
http://localhost:8000/ready
```

## 2. Docker Setup

Make sure Docker Desktop is installed and running.

Check Docker version:

```powershell
docker --version
```

Check Docker engine:

```powershell
docker info
```

## 3. Build Docker Image

Run this command from the project root directory:

```powershell
docker build -t order-tracking-api .
```

This builds a Docker image using the instructions in the Dockerfile.

## 4. Create and Run Docker Container

Run this command the first time:

```powershell
docker run --env-file .env -p 8000:8000 --name order-tracking-container order-tracking-api
```

Explanation:

- `--env-file .env` – Passes environment variables to the container.
- `-p 8000:8000` – Maps host port 8000 to container port 8000.
- `--name` – Assigns a name to the container.
- `order-tracking-api` – Specifies the Docker image.

**Important:** Keep `.env` locally. Never upload it to GitHub or Docker Hub.

## 5. Start an Existing Container

After creating the container once, use:

```powershell
docker start order-tracking-container
```

Do not use `docker run` again for the same container name.

## 6. Check Running Containers

Show running containers:

```powershell
docker ps
```

Show all containers, including stopped ones:

```powershell
docker ps -a
```

## 7. View Container Logs

```powershell
docker logs order-tracking-container
```

Follow live logs:

```powershell
docker logs -f order-tracking-container
```

Request logs should include the request ID, HTTP method, endpoint, response status code, and processing time.

## 8. Stop the Container

```powershell
docker stop order-tracking-container
```

Check container status:

```powershell
docker ps -a
```

A stopped container should show `Exited` status.

## 9. Restart the Container

```powershell
docker start order-tracking-container
```

## 10. Access the Application

Swagger UI:

```text
http://localhost:8000/docs
```

Readiness endpoint:

```text
http://localhost:8000/ready
```

## 11. Docker Image and Container Commands

List Docker images:

```powershell
docker images
```

Inspect a container:

```powershell
docker inspect order-tracking-container
```

Remove a stopped container (only when needed):

```powershell
docker rm order-tracking-container
```

## 12. Important Docker Concepts

| Concept          | Description                                      |
| ---------------- | ------------------------------------------------ |
| Dockerfile       | Contains instructions to build the image.        |
| Docker Image     | Packaged application, runtime, and dependencies. |
| Docker Container | Running instance created from an image.          |
| Docker Hub       | Registry used to share Docker images.            |
| Port Mapping     | Connects the host port to the container port.    |

### Docker Workflow

```text
Dockerfile
    |
    v
Docker Image
    |
    v
Docker Container
    |
    v
Running FastAPI Application
```

**Remember:**

- `docker build` creates an image.
- `docker run` creates and starts a new container.
- `docker start` starts an existing stopped container.
- `docker stop` stops a running container.
- `docker ps` lists running containers.
- `docker logs` displays container logs.

## M10 Status

**Completed:** Request Logging and Docker Containerization.

The FastAPI application has been successfully built into a Docker image and executed inside a Docker container.
