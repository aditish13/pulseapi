"""
PulseAPI — Analytics Views
All data comes from MongoDB via PyMongo aggregations.
Falls back to mock data if MongoDB is not available (for demo/dev without Mongo).
Heavy aggregation endpoints are cached (Redis in Docker, LocMem otherwise) —
see CACHE_TTL_SECONDS in settings.py.
"""
import datetime
import random
import time
import json
from django.conf import settings
from django.core.cache import cache
from django.shortcuts import render
from django.http import JsonResponse
from django.views import View

MOCK_ENDPOINTS = [
    '/api/users', '/api/products', '/api/orders',
    '/api/auth/login', '/api/auth/logout',
    '/api/analytics', '/api/payments', '/api/reports',
]


def _mock_summary():
    return {
        'total_requests': random.randint(45000, 55000),
        'avg_latency_ms': round(random.uniform(120, 180), 1),
        'error_rate_pct': round(random.uniform(2.5, 5.5), 2),
        'unique_ips': random.randint(800, 1200),
    }


def _mock_requests_over_time():
    now = datetime.datetime.utcnow()
    result = []
    for h in range(23, -1, -1):
        ts = now - datetime.timedelta(hours=h)
        result.append({
            'hour': ts.strftime('%H:00'),
            'count': random.randint(1200, 4000),
        })
    return result


def _mock_top_endpoints():
    return [
        {'endpoint': ep, 'count': random.randint(3000, 12000),
         'avg_latency': round(random.uniform(80, 400), 1)}
        for ep in MOCK_ENDPOINTS
    ]


def _mock_status_distribution():
    return [
        {'status': 200, 'count': random.randint(30000, 40000)},
        {'status': 201, 'count': random.randint(5000, 8000)},
        {'status': 400, 'count': random.randint(2000, 4000)},
        {'status': 401, 'count': random.randint(500, 1500)},
        {'status': 404, 'count': random.randint(1000, 2500)},
        {'status': 500, 'count': random.randint(200, 600)},
    ]


def _mock_method_distribution():
    return [
        {'method': 'GET', 'count': random.randint(25000, 35000)},
        {'method': 'POST', 'count': random.randint(8000, 14000)},
        {'method': 'PUT', 'count': random.randint(3000, 6000)},
        {'method': 'DELETE', 'count': random.randint(500, 2000)},
    ]


def _mock_recent_logs():
    logs = []
    now = datetime.datetime.utcnow()
    statuses = [200]*6 + [201]*2 + [400, 500]
    for i in range(20):
        logs.append({
            'endpoint': random.choice(MOCK_ENDPOINTS),
            'method': random.choice(['GET', 'POST', 'PUT', 'DELETE']),
            'status': random.choice(statuses),
            'latency_ms': round(random.uniform(20, 800), 1),
            'timestamp': (now - datetime.timedelta(seconds=i*45)).strftime('%Y-%m-%dT%H:%M:%S') + 'Z',
            'ip': f'192.168.{random.randint(0,255)}.{random.randint(1,254)}',
        })
    return logs


# ── Real MongoDB queries (each falls back to mock on any error) ─────────────

def _query_summary():
    from analytics.db import get_collection
    col = get_collection('api_logs')
    total = col.count_documents({})
    if total == 0:
        return _mock_summary()
    pipeline = [{'$group': {
        '_id': None,
        'avg_latency': {'$avg': '$latency_ms'},
        'total': {'$sum': 1},
        'errors': {'$sum': {'$cond': [{'$gte': ['$status', 400]}, 1, 0]}},
    }}]
    agg = list(col.aggregate(pipeline))
    if not agg:
        return _mock_summary()
    r = agg[0]
    unique_ips = len(col.distinct('ip'))
    return {
        'total_requests': r['total'],
        'avg_latency_ms': round(r['avg_latency'], 1),
        'error_rate_pct': round(r['errors'] / r['total'] * 100, 2),
        'unique_ips': unique_ips,
    }


def _query_requests_over_time():
    from analytics.db import get_collection
    col = get_collection('api_logs')
    if col.count_documents({}) == 0:
        return _mock_requests_over_time()
    cutoff = datetime.datetime.utcnow() - datetime.timedelta(hours=24)
    pipeline = [
        {'$match': {'timestamp': {'$gte': cutoff}}},
        {'$group': {
            '_id': {'$dateToString': {'format': '%H:00', 'date': '$timestamp'}},
            'count': {'$sum': 1},
        }},
        {'$sort': {'_id': 1}},
        {'$project': {'hour': '$_id', 'count': 1, '_id': 0}},
    ]
    return list(col.aggregate(pipeline)) or _mock_requests_over_time()


def _query_top_endpoints():
    from analytics.db import get_collection
    col = get_collection('api_logs')
    if col.count_documents({}) == 0:
        return _mock_top_endpoints()
    pipeline = [
        {'$group': {
            '_id': '$endpoint',
            'count': {'$sum': 1},
            'avg_latency': {'$avg': '$latency_ms'},
        }},
        {'$sort': {'count': -1}},
        {'$limit': 8},
        {'$project': {'endpoint': '$_id', 'count': 1, 'avg_latency': {'$round': ['$avg_latency', 1]}, '_id': 0}},
    ]
    return list(col.aggregate(pipeline)) or _mock_top_endpoints()


def _query_status_distribution():
    from analytics.db import get_collection
    col = get_collection('api_logs')
    if col.count_documents({}) == 0:
        return _mock_status_distribution()
    pipeline = [
        {'$group': {'_id': '$status', 'count': {'$sum': 1}}},
        {'$sort': {'_id': 1}},
        {'$project': {'status': '$_id', 'count': 1, '_id': 0}},
    ]
    return list(col.aggregate(pipeline)) or _mock_status_distribution()


def _query_method_distribution():
    from analytics.db import get_collection
    col = get_collection('api_logs')
    if col.count_documents({}) == 0:
        return _mock_method_distribution()
    pipeline = [
        {'$group': {'_id': '$method', 'count': {'$sum': 1}}},
        {'$project': {'method': '$_id', 'count': 1, '_id': 0}},
    ]
    return list(col.aggregate(pipeline)) or _mock_method_distribution()


def _query_recent_logs():
    from analytics.db import get_collection
    col = get_collection('api_logs')
    if col.count_documents({}) == 0:
        return _mock_recent_logs()
    docs = list(col.find({}, {'_id': 0}).sort('timestamp', -1).limit(20))
    for d in docs:
        if isinstance(d.get('timestamp'), datetime.datetime):
            # Explicit UTC marker (trailing Z) so the browser can convert
            # this to the viewer's local timezone instead of displaying
            # the raw UTC value as if it were already local time.
            d['timestamp'] = d['timestamp'].strftime('%Y-%m-%dT%H:%M:%S') + 'Z'
    return docs or _mock_recent_logs()


def _cached(cache_key, query_fn, mock_fn):
    """
    Read-through cache: try the cache first, fall back to MongoDB, fall back
    to mock data if Mongo is unreachable. This is what actually backs the
    "Redis-backed caching" claim — without this, every dashboard refresh
    re-ran the full aggregation pipeline.
    """
    cached_value = cache.get(cache_key)
    if cached_value is not None:
        return cached_value
    try:
        value = query_fn()
    except Exception:
        value = mock_fn()
    cache.set(cache_key, value, settings.CACHE_TTL_SECONDS)
    return value


# ── API endpoints ─────────────────────────────────────────────────────────

class SummaryView(View):
    def get(self, request):
        data = _cached('summary', _query_summary, _mock_summary)
        return JsonResponse(data)


class RequestsOverTimeView(View):
    def get(self, request):
        data = _cached('requests_over_time', _query_requests_over_time, _mock_requests_over_time)
        return JsonResponse({'data': data})


class TopEndpointsView(View):
    def get(self, request):
        data = _cached('top_endpoints', _query_top_endpoints, _mock_top_endpoints)
        return JsonResponse({'data': data})


class StatusDistributionView(View):
    def get(self, request):
        data = _cached('status_distribution', _query_status_distribution, _mock_status_distribution)
        return JsonResponse({'data': data})


class MethodDistributionView(View):
    def get(self, request):
        data = _cached('method_distribution', _query_method_distribution, _mock_method_distribution)
        return JsonResponse({'data': data})


class RecentLogsView(View):
    """Not cached — this should always show the freshest events."""
    def get(self, request):
        try:
            data = _query_recent_logs()
        except Exception:
            data = _mock_recent_logs()
        return JsonResponse({'data': data})


class IngestView(View):
    """
    POST /api/ingest/ — accept a new API log event from an external caller.

    Requires an X-API-Key header (see settings.INGEST_API_KEY) and is
    rate-limited per IP, since this endpoint writes directly to the
    database and was previously wide open to anyone.
    """
    RATE_LIMIT_PER_MINUTE = 60

    def _rate_limited(self, request):
        ip = request.META.get('REMOTE_ADDR', 'unknown')
        window = 60
        bucket = int(time.time() // window)
        key = f'ratelimit:ingest:{ip}:{bucket}'
        try:
            count = cache.incr(key)
        except ValueError:
            # key didn't exist yet in this window
            cache.set(key, 1, window)
            count = 1
        return count > self.RATE_LIMIT_PER_MINUTE

    def post(self, request):
        api_key = request.headers.get('X-API-Key', '')
        if api_key != settings.INGEST_API_KEY:
            return JsonResponse({'error': 'missing or invalid X-API-Key header'}, status=401)

        if self._rate_limited(request):
            return JsonResponse(
                {'error': f'rate limit exceeded — max {self.RATE_LIMIT_PER_MINUTE} requests/minute per IP'},
                status=429,
            )

        try:
            body = json.loads(request.body)
            required = {'endpoint', 'method', 'status', 'latency_ms'}
            if not required.issubset(body.keys()):
                return JsonResponse({'error': f'Missing fields: {required - body.keys()}'}, status=400)
            body['timestamp'] = datetime.datetime.utcnow()
            from analytics.db import get_collection
            get_collection('api_logs').insert_one(body)
            body.pop('_id', None)
            body['timestamp'] = body['timestamp'].isoformat()
            # A new event invalidates the cached aggregates so the
            # dashboard reflects it within one refresh cycle.
            for key in ('summary', 'requests_over_time', 'top_endpoints',
                        'status_distribution', 'method_distribution'):
                cache.delete(key)
            return JsonResponse({'status': 'ok', 'document': body}, status=201)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


class HealthView(View):
    """
    GET /api/health/ — real health check of the app's actual dependencies
    (MongoDB, cache/Redis), not a hardcoded 200. Useful for load balancers,
    uptime monitors, or just checking the stack is wired up correctly.
    Excluded from self-monitoring logging so health-check polling doesn't
    pollute the traffic stats.
    """
    def get(self, request):
        mongo_ok = True
        try:
            from analytics.db import get_db
            get_db().command('ping')
        except Exception:
            mongo_ok = False

        cache_ok = True
        try:
            cache.set('healthcheck_probe', '1', 5)
            cache_ok = cache.get('healthcheck_probe') == '1'
        except Exception:
            cache_ok = False

        healthy = mongo_ok and cache_ok
        return JsonResponse(
            {'status': 'ok' if healthy else 'degraded', 'mongo': mongo_ok, 'cache': cache_ok},
            status=200 if healthy else 503,
        )


class DemoEndpointView(View):
    """
    A tiny "customer" API surface that exists purely so there's something
    real to generate traffic against — see `python manage.py
    simulate_traffic`. Every request here is logged automatically by
    RequestLoggingMiddleware into the same api_logs collection as
    everything else, so this is what lets the dashboard show genuinely
    real, self-collected traffic instead of only seeded data.

    Deliberately introduces realistic variable latency and occasional
    4xx/5xx responses so the resulting status/latency distributions look
    like a real service instead of a flat 100%-success line.
    """
    def dispatch(self, request, *args, **kwargs):
        time.sleep(random.uniform(0.01, 0.25))
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, name):
        if random.random() < 0.04:
            return JsonResponse({'error': 'internal error'}, status=500)
        if random.random() < 0.08:
            return JsonResponse({'error': 'not found'}, status=404)
        return JsonResponse({'resource': name, 'items': []})

    def post(self, request, name):
        if random.random() < 0.05:
            return JsonResponse({'error': 'invalid payload'}, status=400)
        return JsonResponse({'resource': name, 'created': True}, status=201)


# ── Dashboard HTML view ───────────────────────────────────────────────────
def dashboard(request):
    return render(request, 'dashboard.html')