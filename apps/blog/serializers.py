from typing import Any

from django.utils.text import slugify
from rest_framework import serializers

from apps.auths.models import User
from apps.blog.models import Category, Comment, Post, Tag

SLUG_SUFFIX_RESERVE = 6  # place for "-12345", the same rule as in seed
FIRST_SLUG_SUFFIX = 2
DEFAULT_SLUG = "post"  # slugify("!!!") or a Cyrillic title gives ""


def unique_post_slug(title: str) -> str:
    """my-post, my-post-2, my-post-3 ... like in seed."""
    max_length: int = Post._meta.get_field("slug").max_length
    base: str = slugify(title)[: max_length - SLUG_SUFFIX_RESERVE].strip("-") or DEFAULT_SLUG
    used: set[str] = set(Post.objects.filter(slug__startswith=base).values_list("slug", flat=True))
    slug: str = base
    suffix: int = FIRST_SLUG_SUFFIX
    while slug in used:
        slug = f"{base}-{suffix}"
        suffix += 1
    return slug


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "first_name", "last_name"]


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["id", "name", "slug"]


class PostListSerializer(serializers.ModelSerializer):
    """Answer: objects instead of ids."""

    author = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)  # no category -> null
    tags = TagSerializer(many=True, read_only=True)
    comments_count = serializers.IntegerField(read_only=True)  # from annotate(), not a field

    class Meta:
        model = Post
        fields = [
            "id",
            "title",
            "slug",
            "author",
            "category",
            "tags",
            "comments_count",
            "created_at",
        ]


class PostDetailSerializer(PostListSerializer):
    class Meta(PostListSerializer.Meta):
        fields = [*PostListSerializer.Meta.fields, "body", "updated_at"]


class PostWriteSerializer(serializers.ModelSerializer):
    """Input: category and tags are ids. ModelSerializer checks the ids and the status."""

    class Meta:
        model = Post
        fields = ["title", "body", "category", "tags", "status"]

    def create(self, validated_data: dict[str, Any]) -> Post:
        validated_data["slug"] = unique_post_slug(validated_data["title"])
        return super().create(validated_data)  # author comes from save(author=...)


class CommentSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "author", "body", "created_at"]
        read_only_fields = ["id", "created_at"]
