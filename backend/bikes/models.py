from django.conf import settings
from django.db import models

from .validators import validate_bike_code


class Bike(models.Model):
    code = models.CharField(
        max_length=16,
        unique=True,
        validators=[validate_bike_code],
    )

    location = models.CharField(max_length=100)
    is_available = models.BooleanField(default=True)

    rented_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.code