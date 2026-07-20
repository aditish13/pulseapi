"""
Seed script — generates realistic fake API log events into MongoDB.
Run with:  python manage.py seed_logs --count 500
Or call seed_data() programmatically.
"""
import random
import datetime
from analytics.db import get_collection

ENDPOINTS = [
    '/api/users', '/api/products', '/api/orders',
    '/api/auth/login', '/api/auth/logout',
    '/api/analytics', '/api/payments', '/api/reports',
]
METHODS = ['GET', 'POST', 'PUT', 'DELETE']
STATUS_WEIGHTS = [200]*60 + [201]*15 + [400]*10 + [401]*5 + [403]*3 + [404]*5 + [500]*2


def seed_data(count=500):
    col = get_collection('api_logs')
    col.drop()
    now = datetime.datetime.utcnow()
    docs = []
    for i in range(count):
        ts = now - datetime.timedelta(
            hours=random.randint(0, 167),   # last 7 days
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59),
        )
        endpoint = random.choice(ENDPOINTS)
        method = random.choice(METHODS)
        status = random.choice(STATUS_WEIGHTS)
        latency = round(random.uniform(20, 800), 2)   # ms
        docs.append({
            'endpoint': endpoint,
            'method': method,
            'status': status,
            'latency_ms': latency,
            'timestamp': ts,
            'ip': f'192.168.{random.randint(0,255)}.{random.randint(1,254)}',
            'user_agent': random.choice([
                'Mozilla/5.0', 'curl/7.88', 'PostmanRuntime/7.36', 'python-requests/2.31',
            ]),
        })
    col.insert_many(docs)
    print(f'Seeded {count} documents into api_logs.')


if __name__ == '__main__':
    seed_data()
