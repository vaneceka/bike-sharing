from dj_rest_auth.registration.serializers import RegisterSerializer
from dj_rest_auth.serializers import UserDetailsSerializer
from rest_framework import serializers


class RegisterWithNameSerializer(RegisterSerializer):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)

    def get_cleaned_data(self):
        data = super().get_cleaned_data()
        data["first_name"] = self.validated_data["first_name"]
        data["last_name"] = self.validated_data["last_name"]
        return data


class UserDetailsWithStaffSerializer(UserDetailsSerializer):
    class Meta(UserDetailsSerializer.Meta):
        fields = (*UserDetailsSerializer.Meta.fields, 'is_staff')
        read_only_fields = (*UserDetailsSerializer.Meta.read_only_fields, 'is_staff')
