
import contextvars

# Stores the request ID separately for each request context.
request_id_context = contextvars.ContextVar(
    "request_id",
    default="no-request-id"
)

