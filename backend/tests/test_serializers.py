
import pytest

from bikes.models import Bike
from bikes.serializers import BikeSerializer


pytestmark = pytest.mark.django_db


def test_valid_bike():
    serializer = BikeSerializer(data={
        "code": "BK-001",
        "location": "University",
    })

    assert serializer.is_valid()


@pytest.mark.parametrize("code", [
    "BK-123",
    "BK-1234",
    "BK-12345",
    "BK-123456",
])
def test_valid_bike_codes(code):
    serializer = BikeSerializer(data={
        "code": code,
        "location": "University",
    })

    assert serializer.is_valid()


@pytest.mark.parametrize("code", [
    "",
    "ABC",
    "BK-12",
    "BK-1234567",
    "BK-ABC",
    "bk-123",
    "BK123",
    "BK-12A",
    "XX-123",
    None,
])
def test_invalid_bike_codes(code):
    serializer = BikeSerializer(data={
        "code": code,
        "location": "University",
    })

    assert not serializer.is_valid()
    assert "code" in serializer.errors


@pytest.mark.parametrize("location", [
    "",
    " ",
    "   ",
    None,
    "A" * 101,
])
def test_invalid_location(location):
    serializer = BikeSerializer(data={
        "code": "BK-001",
        "location": location,
    })

    assert not serializer.is_valid()
    assert "location" in serializer.errors


def test_location_is_trimmed():
    serializer = BikeSerializer(data={
        "code": "BK-001",
        "location": "  University  ",
    })

    assert serializer.is_valid()
    assert serializer.validated_data["location"] == "University"


@pytest.mark.parametrize("field", [
    "code",
    "location",
])
def test_missing_required_field(field):
    data = {
        "code": "BK-001",
        "location": "University",
    }

    del data[field]

    serializer = BikeSerializer(data=data)

    assert not serializer.is_valid()
    assert field in serializer.errors


def test_duplicate_bike_code():
    Bike.objects.create(
        code="BK-001",
        location="University",
    )

    serializer = BikeSerializer(data={
        "code": "BK-001",
        "location": "City center",
    })

    assert not serializer.is_valid()
    assert "code" in serializer.errors


def test_save_bike():
    serializer = BikeSerializer(data={
        "code": "BK-001",
        "location": "University",
    })

    assert serializer.is_valid()

    bike = serializer.save()

    assert bike.pk is not None
    assert bike.code == "BK-001"
    assert bike.location == "University"
    assert bike.is_available is True
    assert bike.rented_by is None
    assert bike.updated_at is not None
    assert Bike.objects.filter(pk=bike.pk).exists()


def test_bike_serialization():
    bike = Bike.objects.create(
        code="BK-001",
        location="University",
    )

    serializer = BikeSerializer(bike)

    assert set(serializer.data) == {
        "id",
        "code",
        "location",
        "is_available",
        "rented_by",
        "updated_at",
    }

    assert serializer.data["id"] == bike.pk
    assert serializer.data["code"] == "BK-001"
    assert serializer.data["location"] == "University"
    assert serializer.data["is_available"] is True
    assert serializer.data["rented_by"] is None
    assert serializer.data["updated_at"] is not None


@pytest.mark.parametrize("field,value", [
    ("id", 100),
    ("is_available", False),
    ("rented_by", 1),
    ("updated_at", "2026-01-01T12:00:00Z"),
])
def test_read_only_fields_are_rejected(field, value):
    serializer = BikeSerializer(data={
        "code": "BK-001",
        "location": "University",
        field: value,
    })

    assert not serializer.is_valid()
    assert field in serializer.errors


def test_unknown_field_is_rejected():
    serializer = BikeSerializer(data={
        "code": "BK-001",
        "location": "University",
        "unknown_field": "value",
    })

    assert not serializer.is_valid()
    assert "unknown_field" in serializer.errors
