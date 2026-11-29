from typing import Any

from django.core.cache import cache
from django.db.models import Count, Prefetch, Q, QuerySet
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.viewsets import ViewSet

from apps.blog.models import Category, Post, Tag
from apps.blog.permissions import IsAuthorOrStaffCanDelete
from apps.blog.serializers import (
    CategorySerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email
from apps.common.mixins import ObjectLookupMixin, ValidationMixin

POSTS_PAGE_SIZE = 10
CACHE_TIMEOUT_SECONDS = 10 * 60  # 10 minutes
CATEGORIES_CACHE_KEY = "categories"
TAGS_CACHE_KEY = "tags"
CATEGORY_QUERY_PARAM = "category"
ID_REGEX = r"\d+"  # /posts/abc -> 404 from the router, not 500


def cached_list(key: str, queryset: QuerySet, serializer_class: type[BaseSerializer]) -> Any:
    """Look in Redis first. Not there -> read the DB, put the answer into Redis."""
    data: Any = cache.get(key)
    if data is None:
        data = serializer_class(queryset, many=True).data
        cache.set(key, data, CACHE_TIMEOUT_SECONDS)
    return data


class PostPagination(PageNumberPagination):
    page_size = POSTS_PAGE_SIZE


class CategoryViewSet(ViewSet):
    permission_classes = [AllowAny]

    def list(self, request: Request) -> Response:
        categories: QuerySet[Category] = Category.objects.order_by("name")
        data = cached_list(CATEGORIES_CACHE_KEY, categories, CategorySerializer)
        return Response(data, status=status.HTTP_200_OK)


class TagViewSet(ViewSet):
    permission_classes = [AllowAny]

    def list(self, request: Request) -> Response:
        tags: QuerySet[Tag] = Tag.objects.order_by("name")
        data = cached_list(CATEGORIES_CACHE_KEY, tags, TagSerializer)
        return Response(data, status=status.HTTP_200_OK)


class PostViewSet(ValidationMixin, ObjectLookupMixin, ViewSet):
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrStaffCanDelete]
    lookup_value_regex = ID_REGEX

    # ---------- helpers ----------
    def _posts(self) -> QuerySet[Post]:
        """Everything the answer needs, without N+1: 1 JOIN query + 1 query for the tags."""
        return (
            Post.objects.select_related("author", "category")
            .prefetch_related(Prefetch("tags", queryset=Tag.objects.order_by("name")))
            .annotate(comments_count=Count("comments"))
        )

    def _visible_posts(self, request: Request) -> QuerySet[Post]:
        """Published posts + your own drafts. Another user's draft 'doesn't exist'."""
        published = Q(status=Post.Status.PUBLISHED)
        if request.user.is_authenticated:  # AnonymousUser in filter() -> TypeError -> 500
            return self._posts().filter(published | Q(author=request.user))
        return self._posts().filter(published)

    def _get_post(self, request: Request, pk: str) -> Post:
        post: Post = self.get_object_or_404(self._visible_posts(request), pk=pk)
        self.check_object_permissions(request, post)  # a plain ViewSet doesn't do it itself
        return post

    def _detail_response(self, pk: int, status_code: int) -> Response:
        """Read the post again: the saved object has no comments_count and no nested data."""
        post: Post = self._posts().get(pk=pk)
        return Response(PostDetailSerializer(post).data, status=status_code)

    # ---------- endpoints ----------
    def list(self, request: Request) -> Response:
        posts: QuerySet[Post] = (
            self._posts().filter(status=Post.Status.PUBLISHED).order_by("-created_at", "-id")
        )
        category_slug: str | None = request.query_params.get(CATEGORY_QUERY_PARAM)
        if category_slug:
            posts = posts.filter(category__slug=category_slug)  # unknown slug -> empty list
        paginator = PostPagination()
        page = paginator.paginate_queryset(posts, request, view=self)
        return paginator.get_paginated_response(PostListSerializer(page, many=True).data)

    def retrieve(self, request: Request, pk: str) -> Response:
        post: Post = self._get_post(request, pk)
        return Response(PostDetailSerializer(post).data, status=status.HTTP_200_OK)

    def create(self, request: Request) -> Response:
        serializer = self.get_valid_serializer(PostWriteSerializer, data=request.data)
        post: Post = serializer.save(author=request.user)  # the client can't choose the author
        return self._detail_response(post.pk, status.HTTP_201_CREATED)

    def partial_update(self, request: Request, pk: str) -> Response:
        post: Post = self._get_post(request, pk)
        serializer = self.get_valid_serializer(
            PostWriteSerializer, instance=post, data=request.data, partial=True
        )
        serializer.save()  # no slug in the serializer -> the slug doesn't change
        return self._detail_response(post.pk, status.HTTP_200_OK)

    def destroy(self, request: Request, pk: str) -> Response:
        post: Post = self._get_post(request, pk)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"], url_path="comments")
    def comments(self, request: Request, pk: str) -> Response:
        # no check_object_permissions here: any logged-in user may comment
        post: Post = self.get_object_or_404(
            Post.objects.filter(status=Post.Status.PUBLISHED).select_related("author"), pk=pk
        )
        if request.method == "GET":
            comments = post.comments.select_related("author").order_by("created_at", "id")
            return Response(CommentSerializer(comments, many=True).data, status=status.HTTP_200_OK)

        serializer = self.get_valid_serializer(CommentSerializer, data=request.data)
        comment = serializer.save(post=post, author=request.user)
        if post.author_id != request.user.id:  # no email about your own comment
            send_new_comment_email.delay(comment.id)  # the id, not the object: JSON
        return Response(serializer.data, status=status.HTTP_201_CREATED)
