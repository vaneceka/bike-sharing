from dj_rest_auth.serializers import UserDetailsSerializer

class UserDetailsWithStaffSerializer(UserDetailsSerializer):
    class Meta(UserDetailsSerializer.Meta):
        fields = (*UserDetailsSerializer.Meta.fields, 'is_staff')
        read_only_fields = (*UserDetailsSerializer.Meta.read_only_fields, 'is_staff')