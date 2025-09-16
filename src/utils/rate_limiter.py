from collections import defaultdict, deque
import time
from functools import wraps
from flask import request, jsonify

def rate_limit(requests=100, window=60):
    """
    Simple in-memory rate limiting decorator.
    Note: This is not suitable for a distributed environment as it stores state in-memory.
    For production, consider using a persistent store like Redis.
    """
    rate_limits = defaultdict(deque)

    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            # Using request.remote_addr is a simple approach but can be spoofed
            # and may not work well with proxies. Consider a more robust identifier.
            ip = request.remote_addr
            now = time.time()

            # Remove old requests outside the time window
            while rate_limits[ip] and rate_limits[ip][0] <= now - window:
                rate_limits[ip].popleft()

            if len(rate_limits[ip]) >= requests:
                return jsonify({
                    "success": False,
                    "message": "Too many requests. Please try again later."
                }), 429

            rate_limits[ip].append(now)
            return f(*args, **kwargs)
        return wrapped
    return decorator
