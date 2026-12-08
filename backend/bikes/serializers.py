from collections.abc import Mapping

from rest_framework import serializers

from .models import Bike


class BikeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bike
        fields = (
            "id",
            "code",
            "location",
            "is_available",
            "rented_by",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "is_available",
            "rented_by",
            "updated_at",
        )

    def to_internal_value(self, data):
        """Reject unknown and read-only fields."""
        if not isinstance(data, Mapping):
            raise serializers.ValidationError("Expected an object.")

        errors = {}

        for name in data:
            if name not in self.fields:
                errors[name] = "Unknown field."
            elif self.fields[name].read_only:
                errors[name] = "This field is read-only."

        if errors:
            raise serializers.ValidationError(errors)

        return super().to_internal_value(data)