from typing import Any

from django.db.models import Model, QuerySet
from rest_framework.exceptions import NotFound
from rest_framework.serializers import BaseSerializer

NOT_FOUND_MEASSAGE = "Not found."


class ValidationMixin:
    """Check the data or answer 400:" written once for every ViewSet."""

    def get_valid_serializer(
            self, serializer_class: type[BaseSerializer], **kwargs: Any
    ) -> BaseSerializer:
        serializer: BaseSerializer = serializer_class(context={"request": self.request}, **kwargs)
        serializer.is_valid(raise_exception=True) # invalid data -> 400 with the errors
        return serializer


class ObjectLookupMixin:
    """Find the object or answer 404: writen once for every ViewSet."""

    def get_object_or_404(self, queryset: QuerySet, **filters: Any) -> Model:
        obj: Model | None = queryset.filter(**filters).first()
        if obj is None:
            raise NotFound(NOT_FOUND_MEASSAGE)
        return obj
