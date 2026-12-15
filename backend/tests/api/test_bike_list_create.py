import pytest
from django.urls import reverse
from rest_framework import status

from bikes.models import Bike


# Access to the database
pytestmark = pytest.mark.django_db


# GET tests
def test_get_bikes(api_client, user, bike):
    api_client.force_authenticate(user=user)

    response = api_client.get(reverse("bike-list"))

    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) == 1
    assert response.data[0]["code"] == bike.code


def test_only_staff_see_renter_name(api_client, user, admin, bike):
    api_client.force_authenticate(user=admin)
    url = reverse("bike-list")
    assert api_client.get(url).data[0]["rented_by_name"] is None

    bike.rented_by = user
    bike.is_available = False
    bike.save()
    assert api_client.get(url).data[0]["rented_by_name"] == user.username

    user.first_name, user.last_name = "Pepík", "Vomáčka"
    user.save()
    assert api_client.get(url).data[0]["rented_by_name"] == "Pepík Vomáčka"

    api_client.force_authenticate(user=user)
    assert "rented_by_name" not in api_client.get(url).data[0]


def test_get_bikes_unauthenticated(api_client):
    response = api_client.get(reverse("bike-list"))

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# POST tests
def test_create_bike(api_client, admin):
    api_client.force_authenticate(user=admin)

    response = api_client.post(
        reverse("bike-list"),
        {"code": "BK-001", "location": "University"},
        format="json",
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert Bike.objects.filter(code="BK-001").exists()


def test_create_invalid_bike(api_client, admin):
    api_client.force_authenticate(user=admin)

    response = api_client.post(
        reverse("bike-list"),
        {"code": "INVALID", "location": "University"},
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert Bike.objects.count() == 0


def test_create_bike_as_regular_user(api_client, user):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-list"),
        {"code": "BK-001", "location": "University"},
        format="json",
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert Bike.objects.count() == 0


def test_create_bike_unauthenticated(api_client):
    response = api_client.post(
        reverse("bike-list"),
        {"code": "BK-001", "location": "University"},
        format="json",
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert Bike.objects.count() == 0
