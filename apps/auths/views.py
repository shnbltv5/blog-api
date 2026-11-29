from typing import Any

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.auths.serializers import LoginSerializer, RegisterSerializer, UserSerializer
from apps.common.mixins import ValidationMixin

ACCESS_TOKEN_HEADER = "X-Access-Token"
REFRESH_TOKEN_HEADER = "X-Refresh-Token"
ACCESS_TOKEN_KEY = "access"  # the key in the body of TokenRefreshView


class UserViewSet(ValidationMixin, ViewSet):
    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def register(self, request: Request) -> Response:
        serializer = self.get_valid_serializer(RegisterSerializer, data=request.data)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def login(self, request: Request) -> Response:
        serializer = self.get_valid_serializer(LoginSerializer, data=request.data)
        user = serializer.validated_data["user"]
        refresh: RefreshToken = RefreshToken.for_user(user)
        headers: dict[str, str] = {
            ACCESS_TOKEN_HEADER: str(refresh.access_token),
            REFRESH_TOKEN_HEADER: str(refresh),
        }
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK, headers=headers)

    @action(detail=False, methods=["get", "patch"], permission_classes=[IsAuthenticated])
    def me(self, request: Request) -> Response:
        if request.method == "GET":
            return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)
        serializer = self.get_valid_serializer(
            UserSerializer, instance=request.user, data=request.data, partial=True
        )
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class TokenRefreshHeaderView(TokenRefreshView):
    """Simple JWT answers {"access": "..."} in the body; we move the token into a header."""

    permission_classes = [AllowAny]

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        response: Response = super().post(request, *args, **kwargs)  # bad token -> 401
        response[ACCESS_TOKEN_HEADER] = response.data.pop(ACCESS_TOKEN_KEY)
        return response
