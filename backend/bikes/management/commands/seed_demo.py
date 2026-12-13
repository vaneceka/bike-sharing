from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from bikes.models import Bike


class Command(BaseCommand):
    help = "Create demo users and bikes for local development."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data requires DEBUG=True.")

        User = get_user_model()
        with transaction.atomic():
            for username, is_staff, first_name, last_name in (
                ("customer", False, "Pepík", "Vomáčka"),
                ("staff", True, "Tonda", "Řeřicha"),
            ):
                user, created = User.objects.get_or_create(
                    username=username, defaults={"is_staff": is_staff}
                )
                if (user.first_name, user.last_name) != (first_name, last_name):
                    user.first_name = first_name
                    user.last_name = last_name
                    user.save(update_fields=["first_name", "last_name"])
                if created or not user.check_password(username):
                    user.set_password(username)
                    user.save(update_fields=["password"])

            customer = User.objects.get(username="customer")
            for code, location, renter in (
                ("BK-900001", "University", None),
                ("BK-900002", "Train Station", None),
                ("BK-900003", "Library", customer),
            ):
                Bike.objects.get_or_create(
                    code=code,
                    defaults={
                        "location": location,
                        "is_available": renter is None,
                        "rented_by": renter,
                    },
                )

        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
