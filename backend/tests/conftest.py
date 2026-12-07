import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from bikes.models import Bike

# Shared fixtures available to all tests in the tests directory
@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user(
        username="user",
        password="password",
    )


@pytest.fixture
def admin(db):
    return get_user_model().objects.create_user(
        username="admin",
        password="password",
        is_staff=True,
    )


@pytest.fixture
def bike(db):
    return Bike.objects.create(
        code="BK-001",
        location="University",
    )