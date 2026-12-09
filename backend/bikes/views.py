from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response

from .models import Bike
from .serializers import BikeSerializer

from .services import (
    rent_bike,
    return_bike,
    BikeAlreadyRentedError,
    RentalLimitReachedError,
    BikeNotRentedError,
    BikeReturnForbiddenError,
    BikeStateChangedError,
)

class BikeListCreate(generics.ListCreateAPIView):
    queryset = Bike.objects.all()
    serializer_class = BikeSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminUser()]

        return [IsAuthenticated()]


class BikeDelete(generics.DestroyAPIView):
    queryset = Bike.objects.all()
    serializer_class = BikeSerializer
    permission_classes = [IsAdminUser]

    # Override the default destroy method to check bike availability before deletion
    def destroy(self, request, *args, **kwargs):
        bike = self.get_object()

        if not bike.is_available:
            return Response(
                {"detail": "Cannot delete a rented bike."},
                status=status.HTTP_409_CONFLICT,
            )

        return super().destroy(request, *args, **kwargs)




class BikeRent(generics.GenericAPIView):
    queryset = Bike.objects.all()
    serializer_class = BikeSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        if request.data != {}:
            return Response(
                {"detail": "Request body must be empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        bike = self.get_object()

        try:
            bike = rent_bike(bike, request.user)

        except (BikeAlreadyRentedError, RentalLimitReachedError) as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            self.get_serializer(bike).data,
            status=status.HTTP_200_OK,
        )


class BikeReturn(generics.GenericAPIView):
    queryset = Bike.objects.all()
    serializer_class = BikeSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        if request.data != {}:
            return Response(
                {"detail": "Request body must be empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        bike = self.get_object()

        try:
            bike = return_bike(bike, request.user)

        except BikeReturnForbiddenError as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_403_FORBIDDEN,
            )

        except (BikeNotRentedError, BikeStateChangedError) as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            self.get_serializer(bike).data,
            status=status.HTTP_200_OK,
        )
