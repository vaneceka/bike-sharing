
from django.db.models import Exists
from django.utils import timezone

from .models import Bike


MAX_RENTED_BIKES = 5


class BikeAlreadyRentedError(Exception):
    pass


class RentalLimitReachedError(Exception):
    pass


class BikeNotRentedError(Exception):
    pass


class BikeReturnForbiddenError(Exception):
    pass


class BikeStateChangedError(Exception):
    pass

class BikeDeletionForbiddenError(Exception):
    pass


def rent_bike(bike, user):
    rented_bikes = Bike.objects.filter(
        rented_by=user,
        is_available=False,
    )

    limit_reached = Exists(
        rented_bikes[MAX_RENTED_BIKES - 1:MAX_RENTED_BIKES]
    )

    updated = Bike.objects.filter(
        ~limit_reached,
        pk=bike.pk,
        is_available=True,
        rented_by__isnull=True,
    ).update(
        is_available=False,
        rented_by=user,
        updated_at=timezone.now(),
    )

    if updated == 0:
        if rented_bikes.count() >= MAX_RENTED_BIKES:
            raise RentalLimitReachedError(
                f"Maximum of {MAX_RENTED_BIKES} rented bikes reached."
            )

        raise BikeAlreadyRentedError(
            "Bike is already rented."
        )

    bike.refresh_from_db()

    return bike


def return_bike(bike, user):
    if bike.is_available:
        raise BikeNotRentedError(
            "Bike is not rented."
        )

    if bike.rented_by_id != user.pk and not user.is_staff:
        raise BikeReturnForbiddenError(
            "You cannot return this bike."
        )

    updated = Bike.objects.filter(
        pk=bike.pk,
        is_available=False,
        rented_by_id=bike.rented_by_id,
    ).update(
        is_available=True,
        rented_by=None,
        updated_at=timezone.now(),
    )

    if updated == 0:
        raise BikeStateChangedError(
            "Bike state has changed."
        )

    bike.refresh_from_db()

    return bike

def delete_bike(bike: Bike) -> None:
    deleted, _ = Bike.objects.filter(
        pk=bike.pk,
        is_available=True,
        rented_by__isnull=True,
    ).delete()

    if deleted == 0:
        raise BikeDeletionForbiddenError(
            "Cannot delete a rented or missing bike."
        )