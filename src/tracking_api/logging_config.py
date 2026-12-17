
import logging

from tracking_api.request_context import request_id_context


# Automatically attach the current request ID to every log record.
class RequestIdFilter(logging.Filter):
    def filter(self, record):
        record.request_id = request_id_context.get()
        return True


# Configure logging format and request ID filtering.
def configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(request_id)s %(message)s",
       #2026-12-18  INFO  req-123abc  Order created successfully
        force=True
    )

    # Add the filter to all configured logging handlers.
    for handler in logging.root.handlers:
        handler.addFilter(RequestIdFilter())
