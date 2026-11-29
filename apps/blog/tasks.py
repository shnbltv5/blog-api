from celery import shared_task
from django.core.mail import send_mail

from apps.blog.models import Comment


@shared_task
def send_new_comment_email(comment_id: int) -> None:
    """Email the author of the post. Runs in the Celery worker, not in the request."""
    comment: Comment | None = (
        Comment.objects.select_related("author", "post__author").filter(pk=comment_id).first()
    )
    if comment is None or comment.author_id == comment.post.author_id:
        return  # deleted meanwhile, or a comment on your own post
    send_mail(
        subject=f'New comment on "{comment.post.title}"',
        message=f"{comment.author.first_name} {comment.author.last_name} wrote:\n\n{comment.body}",
        from_email=None,  # None = DEFAULT_FROM_EMAIL
        recipient_list=[comment.post.author.email],
    )
