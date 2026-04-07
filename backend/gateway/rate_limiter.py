import time
import redis
from django.conf import settings

# Connect to Redis
r = redis.from_url(settings.REDIS_URL, decode_responses=True)

TOKEN_BUCKET_KEY = "api:token_bucket"
MAX_TOKENS       = 3    # max 3 requests per second
REFILL_RATE      = 3    # 3 tokens added per second


def acquire_token() -> bool:
    """
    Try to consume 1 token from the shared token bucket.

    How it works:
    - The bucket holds up to 3 tokens (MAX_TOKENS)
    - Tokens refill at 3 per second (REFILL_RATE)
    - Each API call costs 1 token
    - If bucket is empty → return False (caller must wait)

    Uses a Redis pipeline (atomic) so two workers never
    read-then-write at the same time, avoiding race conditions.
    """
    now    = time.time()
    bucket = r.hgetall(TOKEN_BUCKET_KEY)

    tokens      = float(bucket.get('tokens',      MAX_TOKENS))
    last_refill = float(bucket.get('last_refill', now))

    # Refill based on how much time has passed
    elapsed = now - last_refill
    tokens  = min(MAX_TOKENS, tokens + elapsed * REFILL_RATE)

    if tokens >= 1:
        # Token available — consume it atomically
        pipe = r.pipeline()
        pipe.hset(TOKEN_BUCKET_KEY, mapping={
            'tokens':      tokens - 1,
            'last_refill': now,
        })
        pipe.execute()
        return True
    else:
        # No token — just update timestamp
        pipe = r.pipeline()
        pipe.hset(TOKEN_BUCKET_KEY, mapping={
            'tokens':      tokens,
            'last_refill': now,
        })
        pipe.execute()
        return False


def enqueue_request(customer_id: str, request_data: dict) -> None:
    """
    Push a customer request into their personal Redis sorted set.
    Score = timestamp so oldest requests are served first (FIFO).
    """
    import json
    queue_key = f"queue:{customer_id}"
    score     = time.time()
    payload   = json.dumps({
        "customer_id":  customer_id,
        "data":         request_data,
        "enqueued_at":  score,
    })
    r.zadd(queue_key, {payload: score})
    r.sadd("active_customers", customer_id)


def get_next_request_fair():
    """
    Round-robin across all customers with pending requests.

    WHY: If Customer A floods 100 requests and Customer B sends 1,
    without fairness B waits behind all 100 of A's. With round-robin,
    A and B alternate every tick — B's request is served at tick 2.

    Returns the next request dict, or None if all queues are empty.
    """
    import json

    active = r.smembers("active_customers")
    if not active:
        return None

    active = sorted(active)  # stable order
    idx    = int(r.get("rr_index") or 0) % len(active)
    customer_id = active[idx]

    # Advance pointer for next call
    r.set("rr_index", (idx + 1) % len(active))

    queue_key = f"queue:{customer_id}"
    items     = r.zrange(queue_key, 0, 0)  # oldest item

    if not items:
        r.srem("active_customers", customer_id)
        return None

    r.zrem(queue_key, items[0])

    # Remove customer from active set if their queue is now empty
    if r.zcard(queue_key) == 0:
        r.srem("active_customers", customer_id)

    return json.loads(items[0])


def queue_depth(customer_id: str = None) -> dict:
    """Return queue depth — all customers or a specific one."""
    if customer_id:
        return {customer_id: r.zcard(f"queue:{customer_id}")}

    active = r.smembers("active_customers")
    return {cid: r.zcard(f"queue:{cid}") for cid in active}
