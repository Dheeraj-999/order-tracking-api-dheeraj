
import os
import random
import asyncio

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Fake Courier Server")

COURIER_DELAY = float(
    os.getenv("COURIER_DELAY_SECONDS", "0.6")
)

FAILURE_RATE = float(
    os.getenv("COURIER_FAILURE_RATE", "0.0")
)

COURIERS = {
    "swiftkart": "IN_TRANSIT",
    "dashline": "OUT_FOR_DELIVERY",
    "bluepost": "DELIVERED"
}


@app.get("/health")
def health_check():
    return {"status": "fake courier server running"}


@app.get("/{courier}/tracking/{order_id}")
async def get_tracking(courier: str, order_id: str):

    if courier not in COURIERS:
        raise HTTPException(
            status_code=404,
            detail="Courier not found"
        )

    await asyncio.sleep(COURIER_DELAY)

    if random.random() < FAILURE_RATE:
        raise HTTPException(
            status_code=503,
            detail=f"{courier} is temporarily unavailable"
        )

    return {
        "courier": courier,
        "order_id": order_id,
        "status": COURIERS[courier],
        "delay": COURIER_DELAY
    }
