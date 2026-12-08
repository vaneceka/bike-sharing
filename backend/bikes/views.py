from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from django.utils import timezone

from .models import Bike
from .serializers import BikeSerializer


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

        updated = Bike.objects.filter(
            pk=bike.pk,
            is_available=True,
            rented_by__isnull=True,
        ).update(
            is_available=False,
            rented_by=request.user,
            updated_at=timezone.now(),
        )

        if updated == 0:
            return Response(
                {"detail": "Bike is already rented."},
                status=status.HTTP_409_CONFLICT,
            )

        bike.refresh_from_db()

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

        if bike.is_available:
            return Response(
                {"detail": "Bike is not rented."},
                status=status.HTTP_409_CONFLICT,
            )

        if bike.rented_by_id != request.user.pk and not request.user.is_staff:
            return Response(
                {"detail": "You cannot return this bike."},
                status=status.HTTP_403_FORBIDDEN,
            )

        updated = Bike.objects.filter(
            pk=bike.pk,
            is_available=False,
            rented_by_id=bike.rented_by_id,
        ).update(
            is_available=True,
            rented_by=None,
            updated_at=timezone.now(),
        )

        if updated == 0:
            return Response(
                {"detail": "Bike state has changed."},
                status=status.HTTP_409_CONFLICT,
            )

        bike.refresh_from_db()

        return Response(
            self.get_serializer(bike).data,
            status=status.HTTP_200_OK,
        )