from collections import Counter

from django.core.management.base import BaseCommand
from django.utils import timezone

from education.services.notices import send_next_notice


class Command(BaseCommand):
    help = "Send due application notices and record their outcomes."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        cutoff = timezone.now()
        outcomes = Counter()
        for _ in range(options["limit"]):
            status = send_next_notice(cutoff)
            if status is None:
                break
            outcomes[status] += 1
        self.stdout.write(f"Processed {sum(outcomes.values())}: {dict(outcomes)}")
