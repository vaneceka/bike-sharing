
import json
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status

from bikes.models import Bike


# Access to the database
pytestmark = pytest.mark.django_db


def test_return_bike(api_client, user, bike):
    bike.is_available = False
    bike.rented_by = user
    bike.save()

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data["id"] == bike.pk
    assert response.data["code"] == bike.code
    assert response.data["location"] == bike.location
    assert response.data["is_available"] is True
    assert response.data["rented_by"] is None

    bike.refresh_from_db()

    assert bike.is_available is True
    assert bike.rented_by is None


def test_return_bike_as_admin(api_client, user, admin, bike):
    bike.is_available = False
    bike.rented_by = user
    bike.save()

    api_client.force_authenticate(user=admin)

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_200_OK

    bike.refresh_from_db()

    assert bike.is_available is True
    assert bike.rented_by is None


def test_return_available_bike(api_client, user, bike):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_409_CONFLICT

    bike.refresh_from_db()

    assert bike.is_available is True
    assert bike.rented_by is None


def test_return_other_users_bike(api_client, user, admin, bike):
    bike.is_available = False
    bike.rented_by = admin
    bike.save()

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == admin


def test_return_bike_unauthenticated(api_client, user, bike):
    bike.is_available = False
    bike.rented_by = user
    bike.save()

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == user


def test_return_nonexistent_bike(api_client, user):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": 999})
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_return_bike_manipulated_data(api_client, user, admin, bike):
    bike.is_available = False
    bike.rented_by = user
    bike.save()

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": bike.pk}),
        {
            "rented_by": admin.pk,
            "is_available": True,
        },
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == user


def test_return_bike_twice(api_client, user, bike):
    bike.is_available = False
    bike.rented_by = user
    bike.save()

    api_client.force_authenticate(user=user)

    url = reverse("bike-return", kwargs={"pk": bike.pk})

    first_response = api_client.post(url)
    second_response = api_client.post(url)

    assert first_response.status_code == status.HTTP_200_OK
    assert second_response.status_code == status.HTTP_409_CONFLICT

    bike.refresh_from_db()

    assert bike.is_available is True
    assert bike.rented_by is None


def test_return_bike_state_changed(api_client, user, bike):
    bike.is_available = False
    bike.rented_by = user
    bike.save()

    api_client.force_authenticate(user=user)

    with patch("bikes.services.Bike.objects.filter") as mock_filter:
        mock_filter.return_value.update.return_value = 0

        response = api_client.post(
            reverse("bike-return", kwargs={"pk": bike.pk})
        )

    assert response.status_code == status.HTTP_409_CONFLICT

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == user


@pytest.mark.parametrize("data", [
    {"code": "BK-999"},
    {"location": "Rome"},
    {"unknown": "value"},
    {"id": 999},
    {"updated_at": "2020-01-01T00:00:00Z"},
    [],
    123,
    "invalid",
    True,
    False,
    None,
])
def test_return_bike_invalid_body(api_client, user, bike, data):
    bike.is_available = False
    bike.rented_by = user
    bike.save()

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": bike.pk}),
        data=json.dumps(data),
        content_type="application/json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == user


def test_return_bike_does_not_affect_other_bike(api_client, user, bike):
    bike.is_available = False
    bike.rented_by = user
    bike.save()

    other_bike = Bike.objects.create(
        code="BK-987654",
        location="University",
        is_available=False,
        rented_by=user,
    )

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_200_OK

    other_bike.refresh_from_db()

    assert other_bike.is_available is False
    assert other_bike.rented_by == user


def test_return_bike_empty_json(api_client, user, bike):
    bike.is_available = False
    bike.rented_by = user
    bike.save()

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": bike.pk}),
        {},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK

    bike.refresh_from_db()

    assert bike.is_available is True
    assert bike.rented_by is None


def test_return_bike_updates_timestamp(api_client, user, bike):
    old_timestamp = timezone.now() - timedelta(days=1)

    Bike.objects.filter(pk=bike.pk).update(
        is_available=False,
        rented_by=user,
        updated_at=old_timestamp,
    )

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-return", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_200_OK

    bike.refresh_from_db()

    assert bike.updated_at > old_timestamp
    assert bike.updated_at <= timezone.now()
