import re

from django.core.exceptions import ValidationError


def validate_bike_code(value: str) -> None:
    if not re.fullmatch(r"BK-[0-9]{3,6}", value):
        raise ValidationError("Invalid bike code format.")