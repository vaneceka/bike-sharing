import pytest
from django.urls import reverse
from rest_framework import status

from bikes.models import Bike

# Access to the database
pytestmark = pytest.mark.django_db


def test_delete_bike(api_client, admin, bike):
    api_client.force_authenticate(user=admin)

    response = api_client.delete(
        reverse("bike-delete", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert not Bike.objects.filter(pk=bike.pk).exists()


def test_delete_rented_bike(api_client, admin, user, bike):
    bike.is_available = False
    bike.rented_by = user
    bike.save()

    api_client.force_authenticate(user=admin)

    response = api_client.delete(
        reverse("bike-delete", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert Bike.objects.filter(pk=bike.pk).exists()


def test_delete_bike_as_regular_user(api_client, user, bike):
    api_client.force_authenticate(user=user)

    response = api_client.delete(
        reverse("bike-delete", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert Bike.objects.filter(pk=bike.pk).exists()


def test_delete_bike_unauthenticated(api_client, bike):
    response = api_client.delete(
        reverse("bike-delete", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert Bike.objects.filter(pk=bike.pk).exists()


def test_delete_nonexistent_bike(api_client, admin):
    api_client.force_authenticate(user=admin)

    response = api_client.delete(
        reverse("bike-delete", kwargs={"pk": 999})
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND