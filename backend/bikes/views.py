from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response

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