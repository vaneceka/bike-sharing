
import json
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from django.db import connections
from rest_framework.test import APIClient

from bikes.views import BikeRent
from bikes.models import Bike


# Access to the database
pytestmark = pytest.mark.django_db


def test_rent_bike(api_client, user, bike):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data["id"] == bike.pk
    assert response.data["code"] == bike.code
    assert response.data["location"] == bike.location
    assert response.data["is_available"] is False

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

    assert response.status_code == status.HTTP_401_UNAUTHORIZED

    bike.refresh_from_db()

    assert bike.is_available is True
    assert bike.rented_by is None


def test_rent_nonexistent_bike(api_client, user):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": 999})
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_rent_bike_manipulated_data(api_client, user, admin, bike):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk}),
        {
            "rented_by": admin.pk,
            "is_available": True,
        },
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST

    bike.refresh_from_db()

    assert bike.is_available is True
    assert bike.rented_by is None


def test_rent_bike_twice(api_client, user, admin, bike):
    url = reverse("bike-rent", kwargs={"pk": bike.pk})

    api_client.force_authenticate(user=user)
    first_response = api_client.post(url)

    api_client.force_authenticate(user=admin)
    second_response = api_client.post(url)

    assert first_response.status_code == status.HTTP_200_OK
    assert second_response.status_code == status.HTTP_409_CONFLICT

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == user


def test_bike_rental_lifecycle(api_client, user, admin, bike):
    rent_url = reverse("bike-rent", kwargs={"pk": bike.pk})
    return_url = reverse("bike-return", kwargs={"pk": bike.pk})

    api_client.force_authenticate(user=user)

    assert api_client.post(rent_url).status_code == status.HTTP_200_OK
    assert api_client.post(return_url).status_code == status.HTTP_200_OK

    api_client.force_authenticate(user=admin)

    assert api_client.post(rent_url).status_code == status.HTTP_200_OK

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == admin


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
def test_rent_bike_invalid_body(api_client, user, bike, data):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk}),
        data=json.dumps(data),
        content_type="application/json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST

    bike.refresh_from_db()

    assert bike.is_available is True
    assert bike.rented_by is None


def test_rent_bike_twice_by_same_user(api_client, user, bike):
    api_client.force_authenticate(user=user)

    url = reverse("bike-rent", kwargs={"pk": bike.pk})

    assert api_client.post(url).status_code == status.HTTP_200_OK
    assert api_client.post(url).status_code == status.HTTP_409_CONFLICT

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == user


def test_rent_bike_does_not_affect_other_bike(api_client, user, bike):
    other_bike = Bike.objects.create(
        code="BK-987654",
        location="University",
    )

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_200_OK

    other_bike.refresh_from_db()

    assert other_bike.is_available is True
    assert other_bike.rented_by is None


def test_rent_bike_empty_json(api_client, user, bike):
    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk}),
        {},
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == user


def test_rent_bike_updates_timestamp(api_client, user, bike):
    old_timestamp = timezone.now() - timedelta(days=1)

    Bike.objects.filter(pk=bike.pk).update(
        updated_at=old_timestamp
    )

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_200_OK

    bike.refresh_from_db()

    assert bike.updated_at > old_timestamp
    assert bike.updated_at <= timezone.now()

@pytest.mark.parametrize("rented_count, expected_status", [
    (0, status.HTTP_200_OK),
    (4, status.HTTP_200_OK),
    (5, status.HTTP_409_CONFLICT),
])
def test_rent_bike_limit(
    api_client, user, bike, rented_count, expected_status
):
    for i in range(rented_count):
        Bike.objects.create(
            code=f"BK-{900000 + i}",
            location="University",
            is_available=False,
            rented_by=user,
        )

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk})
    )

    assert response.status_code == expected_status

    bike.refresh_from_db()

    if expected_status == status.HTTP_200_OK:
        assert bike.is_available is False
        assert bike.rented_by == user
        expected_count = rented_count + 1
    else:
        assert bike.is_available is True
        assert bike.rented_by is None
        expected_count = rented_count

    assert Bike.objects.filter(
        rented_by=user,
        is_available=False,
    ).count() == expected_count

def test_rent_bike_after_reaching_limit(api_client, user, bike):
    rented_bikes = [
        Bike.objects.create(
            code=f"BK-{900000 + i}",
            location="University",
            is_available=False,
            rented_by=user,
        )
        for i in range(5)
    ]

    api_client.force_authenticate(user=user)

    rent_url = reverse("bike-rent", kwargs={"pk": bike.pk})
    return_url = reverse(
        "bike-return",
        kwargs={"pk": rented_bikes[0].pk},
    )

    assert api_client.post(rent_url).status_code == status.HTTP_409_CONFLICT
    assert api_client.post(return_url).status_code == status.HTTP_200_OK
    assert api_client.post(rent_url).status_code == status.HTTP_200_OK

    assert Bike.objects.filter(
        rented_by=user,
        is_available=False,
    ).count() == 5

def test_rent_bike_limit_is_per_user(api_client, user, admin, bike):
    for i in range(5):
        Bike.objects.create(
            code=f"BK-{900000 + i}",
            location="University",
            is_available=False,
            rented_by=admin,
        )

    api_client.force_authenticate(user=user)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_200_OK

    bike.refresh_from_db()

    assert bike.is_available is False
    assert bike.rented_by == user

def test_rent_bike_limit_as_admin(api_client, admin, bike):
    for i in range(5):
        Bike.objects.create(
            code=f"BK-{900000 + i}",
            location="University",
            is_available=False,
            rented_by=admin,
        )

    api_client.force_authenticate(user=admin)

    response = api_client.post(
        reverse("bike-rent", kwargs={"pk": bike.pk})
    )

    assert response.status_code == status.HTTP_409_CONFLICT

    bike.refresh_from_db()

    assert bike.is_available is True
    assert bike.rented_by is None

    assert Bike.objects.filter(
        rented_by=admin,
        is_available=False,
    ).count() == 5

@pytest.mark.django_db(transaction=True)
def test_rent_bike_limit_concurrent_requests(user, bike):
    for i in range(4):
        Bike.objects.create(
            code=f"BK-{900000 + i}",
            location="University",
            is_available=False,
            rented_by=user,
        )

    other_bike = Bike.objects.create(
        code="BK-900004",
        location="University",
    )

    barrier = Barrier(2)
    original_get_object = BikeRent.get_object

    def synchronized_get_object(view):
        obj = original_get_object(view)
        barrier.wait(timeout=10)
        return obj

    def rent_bike(bike_id):
        try:
            client = APIClient()
            client.force_authenticate(user=user)

            response = client.post(
                reverse("bike-rent", kwargs={"pk": bike_id})
            )

            return response.status_code
        finally:
            connections.close_all()

    with patch.object(
        BikeRent,
        "get_object",
        synchronized_get_object,
    ):
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(rent_bike, bike.pk)
            second = executor.submit(rent_bike, other_bike.pk)

            results = [
                first.result(),
                second.result(),
            ]

    assert sorted(results) == [
        status.HTTP_200_OK,
        status.HTTP_409_CONFLICT,
    ]

    assert Bike.objects.filter(
        rented_by=user,
        is_available=False,
    ).count() == 5

    bike.refresh_from_db()
    other_bike.refresh_from_db()

    assert bike.is_available != other_bike.is_available

    for tested_bike in (bike, other_bike):
        if tested_bike.is_available:
            assert tested_bike.rented_by is None
        else:
            assert tested_bike.rented_by == user