
from fastapi import FastAPI, status
from tracking_api.models import OrderCreate

app = FastAPI(
    title="Unified Order Tracking API",
    description="A unified API for tracking orders across multiple courier partners.",
    version="0.1.0"
)


@app.get("/health")
@app.get("/home")
def health_check():
    return {
        "status": "ok",
        "version": "0.1.0",
    }


@app.post("/v1/orders", status_code=status.HTTP_201_CREATED)
def create_order(order: OrderCreate):
    return order
