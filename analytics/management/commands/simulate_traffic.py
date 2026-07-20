"""
Generates real HTTP traffic against this app's own demo endpoints
(/api/demo/<name>/), so the dashboard tracks genuinely real requests
instead of only seeded or manually-ingested data.

Usage:
    python manage.py simulate_traffic --requests 300 --delay 0.05
    python manage.py simulate_traffic --requests 500 --host http://localhost:8000
"""
import random
import time
import urllib.request
import urllib.error

from django.core.management.base import BaseCommand

DEMO_PATHS = ['users', 'orders', 'products', 'payments', 'auth/login', 'reports']
METHODS = ['GET', 'GET', 'GET', 'POST']  # mostly reads, some writes — like a real API


class Command(BaseCommand):
    help = (
        "Send real HTTP requests against this app's own /api/demo/ endpoints "
        "so the dashboard reflects genuine, self-collected traffic."
    )

    def add_arguments(self, parser):
        parser.add_argument('--requests', type=int, default=200, help='Number of requests to send')
        parser.add_argument('--delay', type=float, default=0.05, help='Seconds to wait between requests')
        parser.add_argument('--host', type=str, default='http://localhost:8000', help='Base URL of the running server')

    def handle(self, *args, **options):
        count = options['requests']
        delay = options['delay']
        host = options['host'].rstrip('/')

        sent = 0
        for _ in range(count):
            path = random.choice(DEMO_PATHS)
            method = random.choice(METHODS)
            url = f'{host}/api/demo/{path}/'
            try:
                req = urllib.request.Request(
                    url, method=method,
                    data=b'{}' if method == 'POST' else None,
                    headers={'Content-Type': 'application/json'},
                )
                urllib.request.urlopen(req, timeout=5)
            except urllib.error.HTTPError:
                pass  # expected — the demo endpoint intentionally returns errors sometimes
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'Request to {url} failed: {e}'))

            sent += 1
            if sent % 25 == 0:
                self.stdout.write(f'Sent {sent}/{count} requests...')
            time.sleep(delay)

        self.stdout.write(self.style.SUCCESS(
            f'Done — sent {sent} real requests to {host}. Refresh the dashboard to see them.'
        ))
