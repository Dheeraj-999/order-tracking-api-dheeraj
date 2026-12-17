
import asyncio
import statistics
import time

import httpx


# Main API base URL.
BASE_URL = "http://127.0.0.1:8000"

# Existing order ID in the main API.
ORDER_ID = "ORD-1001"

# Number of tracking requests to run simultaneously.
TOTAL_REQUESTS = 20



async def measure_health(client: httpx.AsyncClient, latencies: list):
    """Send multiple health probes while tracking requests are running."""

    async def check_health():
        # Record when this health request starts.
        start = time.perf_counter()

        try:
            # Call the health endpoint.
            response = await client.get(f"{BASE_URL}/health")
            response.raise_for_status()

            # Record response time in milliseconds.
            elapsed = (time.perf_counter() - start) * 1000
            latencies.append(elapsed)

        except httpx.HTTPError:
            pass

    # Create 30 health requests instead of waiting for each one to finish.
    # This allows probes to remain in flight while the server is busy.
    health_tasks = []

    for _ in range(30):
        health_tasks.append(asyncio.create_task(check_health()))

        # Spread probes slightly across the tracking workload.
        await asyncio.sleep(0.02)

    # Wait for all health measurements to complete.
    await asyncio.gather(*health_tasks)


async def run_benchmark(method: str):
    """Run 20 tracking requests and measure health endpoint latency."""

    latencies = []

    async with httpx.AsyncClient(
        timeout=30,
        headers={
            "X-API-Key": "key-123"
        }
        ) as client:

        # Start measuring health endpoint responsiveness in the background.
        health_task = asyncio.create_task(
            measure_health(client, latencies)
        )

        # Create 20 tracking requests for the selected approach.
        tracking_url = f"{BASE_URL}/v1/benchmark/{method}/{ORDER_ID}"

        start = time.perf_counter()

        try:
            # Send all 20 tracking requests concurrently.
            responses = await asyncio.gather(
                *[
                    client.get(tracking_url)
                    for _ in range(TOTAL_REQUESTS)
                ]
            )

            # Check that all tracking requests succeeded.
            for response in responses:
                response.raise_for_status()

        finally:
            # Stop the background health measurement.
            health_task.cancel()

            try:
                await health_task
            except asyncio.CancelledError:
                pass

        total_time = time.perf_counter() - start

    # Calculate the 95th percentile health latency.
    p95 = statistics.quantiles(latencies, n=20)[18] if len(latencies) >= 20 else None

    return {
        "method": method,
        "tracking_requests": TOTAL_REQUESTS,
        "total_time_seconds": round(total_time, 3),
        "health_samples": len(latencies),
        "health_p95_ms": round(p95, 2) if p95 is not None else "Not enough samples"
    }


async def main():
    """Run the benchmark for all three approaches."""

    for method in ["sync", "thread", "async"]:
        print(f"\nTesting {method} approach...")

        result = await run_benchmark(method)

        print(result)


if __name__ == "__main__":
    asyncio.run(main())
