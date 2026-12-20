
import asyncio
import httpx
from datetime import datetime, timezone


COURIERS = {
    "swiftkart": {
        "delay": 0.6,
        "status": "IN_TRANSIT"
    },
    "dashline": {
        "delay": 0.7,
        "status": "OUT_FOR_DELIVERY"
    },
    "bluepost": {
        "delay": 2.5,
        "status": "DELIVERED"
    }
}


async def mock_courier_api(request: httpx.Request):
    """Simulate external courier API responses."""

    courier =  request.url.path.split("/")[1]
    courier_data = COURIERS[courier]

    await asyncio.sleep(courier_data["delay"])

    return httpx.Response(
        200,
        json={
            "courier": courier,
            "status": courier_data["status"],
            "last_update": datetime.now(timezone.utc).isoformat()
        }
    )


async def fetch_courier_tracking(
    client: httpx.AsyncClient,
    courier: str,
    order_id: str
):
    response = await asyncio.wait_for(
        client.get(f"https://{courier}/tracking/{order_id}"),
        timeout=2.0
    )

    response.raise_for_status()
    return response.json()


async def get_all_courier_tracking(
    client: httpx.AsyncClient,
    order_id: str
):
    semaphore = asyncio.Semaphore(3)

    async def fetch_with_limit(courier: str):
        async with semaphore:
            return await fetch_courier_tracking(
                client, courier, order_id
            )

    tasks = [
        fetch_with_limit(courier)
        for courier in COURIERS
    ]

    responses = await asyncio.gather(
        *tasks,
        return_exceptions=True
    )

    results = []
    errors = []

    for courier, result in zip(COURIERS, responses):
        if isinstance(result, Exception):
            reason = (
                "timeout after 2.0s"
                if isinstance(
                    result,
                    (httpx.TimeoutException, asyncio.TimeoutError)
                )
                else str(result)
            )

            errors.append({
                "courier": courier,
                "reason": reason
            })
        else:
            results.append(result)

    return {
        "order_id": order_id,
        "results": results,
        "errors": errors,
        "partial": bool(errors)
    }
