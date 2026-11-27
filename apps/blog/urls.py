from rest_framework.routers import SimpleRouter

from apps.blog.views import CategoryViewSet, TagViewSet

app_name = "blog"

router = SimpleRouter(trailing_slash=False)
router.register("categories", CategoryViewSet, basename="category")
router.register("tags", TagViewSet, basename="tag")

urlpatterns = router.urls
