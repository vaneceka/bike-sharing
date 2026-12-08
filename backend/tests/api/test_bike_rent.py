
import pytest
from django.urls import reverse
from rest_framework import status

# Access to the database
pytestmark = pytest.mark.django_db


def test_rent_bike(api_client, user, bike):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_200_OK

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == user


def test_rent_already_rented_bike(api_client, user, admin, bike):
    bike.is_available = False
    bike.rented_by = admin
    bike.save()

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_409_CONFLICT

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == admin


def test_rent_bike_unauthenticated(api_client, bike):
    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN

    bike.refresh_from_db()

    assert bike.is_available is True
    assert bike.rented_by is None


def test_rent_nonexistent_bike(api_client, user):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": 999})
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
