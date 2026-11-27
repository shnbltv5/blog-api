from django.db.models import QuerySet
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from apps.blog.models import Category, Tag
from apps.blog.serializers import CategorySerializer, TagSerializer


class CategoryViewSet(ViewSet):
    permission_classes = [AllowAny]

    def list(self, request: Request) -> Response:
        categories: QuerySet[Category] = Category.objects.order_by("name")
        data = CategorySerializer(categories, many=True).data
        return Response(data, status=status.HTTP_200_OK)


class TagViewSet(ViewSet):
    permission_classes = [AllowAny]

    def list(self, request: Request) -> Response:
        tags: QuerySet[Tag] = Tag.objects.order_by("name")
        data = TagSerializer(tags, many=True).data
        return Response(data, status=status.HTTP_200_OK)
