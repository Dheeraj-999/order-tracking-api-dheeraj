import random
import asyncio

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Fake Courier Server")

FAILURE_RATE = 0.0

COURIERS = {
    "swiftkart": {
        "status": "IN_TRANSIT",
        "delay": 0.6
    },
    "dashline": {
        "status": "OUT_FOR_DELIVERY",
        "delay": 2.5
    },
    "bluepost": {
        "status": "DELIVERED",
        "delay": 1.0
    }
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

    courier_data = COURIERS[courier]

    await asyncio.sleep(courier_data["delay"])

    if random.random() < FAILURE_RATE:
        raise HTTPException(
            status_code=503,
            detail=f"{courier} is temporarily unavailable"
        )

    return {
        "courier": courier,
        "order_id": order_id,
        "status": courier_data["status"],
        "delay": courier_data["delay"]
    }