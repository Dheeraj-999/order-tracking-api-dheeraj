import hashlib
import hmac
import json

# Use the same secret stored in your .env file.
from tracking_api.config import settings

# Sample courier webhook event.
payload = {
    "event_id": "EVENT-104",
    "awb": "FS714967523",
    "status": "IN_TRANSIT",
    "occurred_at": "2026-12-17T19:00:00Z"
}

# Convert the JSON payload into bytes.
raw_body = json.dumps(payload).encode("utf-8")

# Generate HMAC-SHA256 signature.
signature = hmac.new(
    settings.WEBHOOK_SECRET.encode("utf-8"),
    raw_body,
    hashlib.sha256
).hexdigest()

# Add the required prefix.
print("X-Signature: sha256=" + signature)

# Print the exact JSON body to send in Swagger.
print("Request Body:")
print(raw_body.decode("utf-8"))


import httpx

#Hum apne FastAPI ke webhook URL /v1/webhooks/courier ko request bhej rahe hain.
# Send the generated JSON body and signature to our FastAPI webhook.
response = httpx.post(
    "http://127.0.0.1:8000/v1/webhooks/courier",
    content=raw_body,
    headers={
        "X-Signature": "sha256=" + signature,
        "Content-Type": "application/json"
    }
)

# Display the API response.
print("HTTP Status:", response.status_code)
print("API Response:", response.json())