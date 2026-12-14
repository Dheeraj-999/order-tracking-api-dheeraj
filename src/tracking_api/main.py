
from fastapi import FastAPI

app = FastAPI(
    title="Unified Order Tracking API",
    description="A unified API for tracking orders across multiple courier partners.",
    version="0.1.0"
)


@app.get("/home")
def health_check():
    return {
        "status": "ok",
        "version": "0.1.0"
    }
