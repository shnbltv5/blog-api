from typing import Any

from django.contrib.auth import password_validation
from rest_framework import serializers

from apps.auths.models import User

EMAIL_TAKEN_MESSAGE = "A user with this email already exists."
INVALID_CREDENTIALS_MESSAGE = "Invalid email or password."


class UserSerializer(serializers.ModelSerializer):
    """The user in answers. PATCH /me can change only the names: email is read-only."""

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name"]
        read_only_fields = ["id", "email"]


class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "password"]
        extra_kwargs = {
            "password": {"write_only": True},  # goes in, never comes out
            "email": {"validators": []},  # we check uniqueness ourselves, after lower()
        }

    def validate_email(self, value: str) -> str:
        email: str = value.lower()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(EMAIL_TAKEN_MESSAGE)
        return email

    def validate_password(self, value: str) -> str:
        password_validation.validate_password(value)  # AUTH_PASSWORD_VALIDATORS
        return value

    def create(self, validated_data: dict[str, Any]) -> User:
        return User.objects.create_user(**validated_data)  # one INSERT, hashed password


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        user: User | None = User.objects.filter(email=attrs["email"].lower()).first()
        # one message for every case: the answer must not show if the email exists
        if user is None or not user.is_active or not user.check_password(attrs["password"]):
            raise serializers.ValidationError(INVALID_CREDENTIALS_MESSAGE)
        attrs["user"] = user
        return attrs
