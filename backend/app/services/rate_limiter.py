from collections import defaultdict, deque
import threading
import time

_lock = threading.Lock()
_requests: dict[str, deque[float]] = defaultdict(deque)


def is_rate_limited(
    client_ip: str,
    max_requests: int = 20,
    window_seconds: int = 60,
) -> bool:
    """Return True if client_ip has exceeded max_requests in window_seconds."""
    now = time.monotonic()
    cutoff = now - window_seconds
    with _lock:
        timestamps = _requests[client_ip]
        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()
        if len(timestamps) >= max_requests:
            return True
        timestamps.append(now)
        return False


def reset_rate_limiter() -> None:
    """Clear stored timestamps (useful in tests)."""
    with _lock:
        _requests.clear()
