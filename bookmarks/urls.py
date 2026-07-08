"""API URL routing — Day 12's headline feature.

`DefaultRouter` inspects each registered ViewSet and generates every URL for
it automatically: the list/create route, the detail route, one route per
`@action`, AND a browsable API root that links them all. Day 11 spelled out
six `path()`s by hand; here two `register()` calls do the same job and more.

Registering `BookmarkViewSet` alone yields:

    GET/POST         /api/bookmarks/
    GET/PUT/PATCH/DELETE  /api/bookmarks/{pk}/
    POST             /api/bookmarks/bulk_delete/          (@action)
    GET              /api/bookmarks/stats/                (@action)
    POST             /api/bookmarks/{pk}/toggle_favorite/ (@action)
    POST             /api/bookmarks/{pk}/visit/           (@action)
"""
from rest_framework.routers import DefaultRouter

from .views import BookmarkViewSet, TagViewSet

router = DefaultRouter()
router.register('bookmarks', BookmarkViewSet, basename='bookmark')
router.register('tags', TagViewSet, basename='tag')

app_name = 'api'
urlpatterns = router.urls
