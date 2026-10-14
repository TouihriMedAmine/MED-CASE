from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    initials = serializers.SerializerMethodField()
    role_label = serializers.CharField(source='get_role_display', read_only=True)

    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'first_name', 'last_name', 'name',
            'initials', 'role', 'role_label', 'year_label', 'specialty',
            'institution', 'is_active',
        )

    def get_name(self, obj):
        return obj.display_name()

    def get_initials(self, obj):
        return obj.initials()
