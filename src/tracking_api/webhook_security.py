
import hashlib
import hmac

from tracking_api.config import Settings


def verify_webhook_signature(
    raw_body: bytes, #take the original request body as bytes
    signature: str,
    secret: str
) -> bool:
    # Generate HMAC-SHA256 using the raw request body and shared secret.
    expected_signature = hmac.new(
        secret.encode("utf-8"),
        raw_body,
        hashlib.sha256
    ).hexdigest()

    # Add the required sha256= prefix.
    expected_signature = f"sha256={expected_signature}"

    # Compare both signatures securely.
    # compare_digest helps prevent timing-based comparison attacks.
    return hmac.compare_digest(expected_signature, signature)
