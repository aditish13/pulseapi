"""
Self-monitoring middleware.

Logs every real request/response Django handles into the same MongoDB
collection (api_logs) that seed_logs and /api/ingest/ write to. This is
what makes the dashboard reflect genuinely real traffic instead of only
seeded fake data or manually-POSTed events.

Health checks and static files are excluded so they don't pollute the
traffic stats with noise that isn't representative of real usage.
"""
import time
import datetime

EXCLUDED_PREFIXES = ('/static/',)
EXCLUDED_PATHS = {'/api/health/'}


class RequestLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.monotonic()
        response = self.get_response(request)
        elapsed_ms = (time.monotonic() - start) * 1000

        path = request.path
        if path in EXCLUDED_PATHS or path.startswith(EXCLUDED_PREFIXES):
            return response

        try:
            from analytics.db import get_collection
            get_collection('api_logs').insert_one({
                'endpoint': path,
                'method': request.method,
                'status': response.status_code,
                'latency_ms': round(elapsed_ms, 2),
                'timestamp': datetime.datetime.utcnow(),
                'ip': request.META.get('REMOTE_ADDR', '0.0.0.0'),
                'user_agent': request.META.get('HTTP_USER_AGENT', '')[:200],
            })
        except Exception:
            # Never break a real request just because logging failed
            # (e.g. Mongo is temporarily unreachable).
            pass

        return response
