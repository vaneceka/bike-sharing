from .views import BikeListCreate, BikeDelete
from django.urls import path

urlpatterns = [
    path("", BikeListCreate.as_view(), name="bike-list"),
    # Capture the bikes primary key (pk) as an integer from the URL
    path("<int:pk>/", BikeDelete.as_view(), name="bike-delete"),
]