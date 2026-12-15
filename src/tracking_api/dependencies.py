
from tracking_api.repository import order_repository

from fastapi import Header, HTTPException, status
from tracking_api.config import settings
import hmac


def get_order_repository():
    return order_repository

#to verify the api key from the request header and raise an
# exception if the api key is invalid or missing

def verify_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key")
):
    if x_api_key is None or x_api_key not in settings.API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key"
        )

    return x_api_key





def verify_webhook_secret(
    x_webhook_secret: str | None = Header(
        default=None,
        alias="X-Webhook-Secret"
    )
):
    if (
        x_webhook_secret is None
        or not hmac.compare_digest(
            x_webhook_secret,
            settings.WEBHOOK_SECRET
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook secret"
        )

    return x_webhook_secret