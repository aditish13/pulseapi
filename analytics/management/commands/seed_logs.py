from django.core.management.base import BaseCommand
from analytics.seed import seed_data


class Command(BaseCommand):
    help = 'Seed MongoDB with fake API log data'

    def add_arguments(self, parser):
        parser.add_argument('--count', type=int, default=500)

    def handle(self, *args, **options):
        seed_data(options['count'])
        self.stdout.write(self.style.SUCCESS(f"Seeded {options['count']} log documents."))
