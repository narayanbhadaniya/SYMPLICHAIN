import logging
import requests
from celery import shared_task
from django.conf import settings
from .rate_limiter import acquire_token, get_next_request_fair
from .models import APIRequest

logger = logging.getLogger(__name__)

MAX_RETRIES    = 3
EXTERNAL_API   = settings.EXTERNAL_API_URL


@shared_task(bind=True, max_retries=MAX_RETRIES)
def gateway_worker(self):
    """
    Runs every 333ms via Celery Beat (= 3 times per second).

    Flow:
    1. Check token bucket — if empty, skip this tick
    2. Get next request using fair round-robin scheduler
    3. Call external API
    4. Save result to DB
    5. On failure: exponential backoff retry (2s → 4s → 8s)
    """
    # Step 1: Rate check
    if not acquire_token():
        logger.debug("No token available — skipping this tick")
        return

    # Step 2: Get next request (fair round-robin)
    request_payload = get_next_request_fair()
    if not request_payload:
        return  # Queue is empty

    customer_id = request_payload.get("customer_id")
    data        = request_payload.get("data", {})
    db_id       = data.pop("db_id", None)  # internal tracking ID

    logger.info(f"Processing request for customer={customer_id}")

    # Mark as processing in DB
    if db_id:
        APIRequest.objects.filter(id=db_id).update(status='processing')

    try:
        # Step 3: Call the external API
        response = requests.post(
            EXTERNAL_API,
            json=data,
            headers={
                "Authorization": f"Bearer {settings.EXTERNAL_API_KEY}",
                "Content-Type":  "application/json",
            },
            timeout=15,
        )
        response.raise_for_status()  # raises on 4xx/5xx

        result = response.json()
        logger.info(f"Success for customer={customer_id}")

        # Step 4: Save result
        if db_id:
            APIRequest.objects.filter(id=db_id).update(
                status='done',
                result=result,
            )

    except requests.exceptions.HTTPError as exc:
        # Server error (5xx) — retry with exponential backoff
        wait_seconds = 2 ** self.request.retries  # 2s, 4s, 8s
        logger.warning(
            f"HTTP error for customer={customer_id}, "
            f"retry {self.request.retries + 1}/{MAX_RETRIES} in {wait_seconds}s"
        )
        if db_id:
            APIRequest.objects.filter(id=db_id).update(
                retries=self.request.retries + 1
            )
        raise self.retry(exc=exc, countdown=wait_seconds)

    except requests.exceptions.ConnectionError as exc:
        # Network issue — retry
        raise self.retry(exc=exc, countdown=5)

    except Exception as exc:
        # Final failure after all retries
        logger.error(f"Failed permanently for customer={customer_id}: {exc}")
        if db_id:
            APIRequest.objects.filter(id=db_id).update(
                status='failed',
                error=str(exc),
            )
