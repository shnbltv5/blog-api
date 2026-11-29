from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.blog.models import Post


class IsAuthorOrStaffCanDelete(permissions.BasePermission):
    """Read: everyone. PATCH: only the author. DELETE: the author or staff."""

    def has_object_permission(self, request: Request, view: APIView, obj: Post) -> bool:
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.method == "DELETE" and request.user.is_staff:
            return True
        return obj.author_id == request.user.id
