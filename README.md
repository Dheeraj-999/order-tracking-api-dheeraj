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
