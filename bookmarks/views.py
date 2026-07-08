"""ViewSets — the whole point of Day 12.

A ViewSet bundles the CRUD verbs into one class and hands URL generation over
to a router. Compare with Day 11's `APIView`, where every verb was a method and
every URL a hand-written `path()`.

Two flavours are shown on purpose:

  • `BookmarkViewSet(ModelViewSet)` — the batteries-included one. Six endpoints
    (list, create, retrieve, update, partial-update, destroy) from `queryset`
    + `serializer_class`, plus custom `@action`s the router also wires up.
  • `TagViewSet` — built by *composing mixins* onto `GenericViewSet`, so you can
    see what `ModelViewSet` actually is under the hood (it's exactly this set
    of mixins). Here we leave out `UpdateModelMixin` — tags are create/list/
    retrieve/delete only, and a ViewSet lets you opt out that easily.

Filtering/search/ordering backends are set globally in settings; each ViewSet
just declares which fields it opts into.
"""
from django.db.models import Count
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .filters import BookmarkFilter
from .models import Bookmark, Tag
from .serializers import BookmarkSerializer, TagSerializer


class BookmarkViewSet(viewsets.ModelViewSet):
    """`/api/bookmarks/` — full CRUD from one class, plus custom actions."""

    queryset = Bookmark.objects.prefetch_related('tags').all()
    serializer_class = BookmarkSerializer

    # django-filter (?tag=, ?domain=, ?status=, ?is_favorite=, ?since=)
    filterset_class = BookmarkFilter
    # SearchFilter — ?search=. The '=' prefix on domain means exact-match;
    # title/description stay as case-insensitive "contains".
    search_fields = ['title', 'description', '=domain']
    # OrderingFilter — ?ordering=clicks / -created / title …
    ordering_fields = ['created', 'clicks', 'title', 'updated']
    ordering = ['-created']

    # ── Custom actions the router turns into extra endpoints ──────────
    @action(detail=False, methods=['post'])
    def bulk_delete(self, request):
        """POST /api/bookmarks/bulk_delete/  {"ids": [1, 2, 3]}

        A collection-level action (detail=False) — the router hangs it off the
        list URL. Deletes many bookmarks in one round trip.
        """
        ids = request.data.get('ids', [])
        if not isinstance(ids, list) or not ids:
            return Response(
                {'detail': 'Send a non-empty "ids" list.'},
                status=status.HTTP_400_BAD_REQUEST)

        qs = Bookmark.objects.filter(id__in=ids)
        # Count bookmarks *before* deleting — `.delete()` returns a total that
        # also folds in cascaded m2m through-rows, which isn't what we mean.
        deleted = qs.count()
        qs.delete()
        return Response({'deleted': deleted}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def toggle_favorite(self, request, pk=None):
        """POST /api/bookmarks/<id>/toggle_favorite/ — flip the star.

        A detail action (detail=True) — the router gives it the <id>/ prefix.
        """
        bookmark = self.get_object()
        bookmark.is_favorite = not bookmark.is_favorite
        bookmark.save(update_fields=['is_favorite', 'updated'])
        return Response(self.get_serializer(bookmark).data)

    @action(detail=True, methods=['post'])
    def visit(self, request, pk=None):
        """POST /api/bookmarks/<id>/visit/ — count a click, echo the target."""
        bookmark = self.get_object()
        bookmark.clicks += 1
        bookmark.save(update_fields=['clicks', 'updated'])
        return Response({'url': bookmark.url, 'clicks': bookmark.clicks})

    @action(detail=False)
    def stats(self, request):
        """GET /api/bookmarks/stats/ — dashboard summary for the front end."""
        qs = Bookmark.objects.all()
        by_domain = (qs.values('domain')
                     .annotate(count=Count('id'))
                     .order_by('-count')[:5])
        return Response({
            'total': qs.count(),
            'favorites': qs.filter(is_favorite=True).count(),
            'unread': qs.filter(status=Bookmark.Status.UNREAD).count(),
            'total_clicks': sum(qs.values_list('clicks', flat=True)),
            'top_domains': list(by_domain),
        })


class TagViewSet(mixins.CreateModelMixin,
                 mixins.ListModelMixin,
                 mixins.RetrieveModelMixin,
                 mixins.DestroyModelMixin,
                 viewsets.GenericViewSet):
    """`/api/tags/` — list, create, retrieve, destroy (no update).

    Assembled from mixins so the moving parts of a ViewSet are visible. Drop
    `UpdateModelMixin` and PUT/PATCH simply don't exist for tags.
    """

    queryset = Tag.objects.annotate(_n=Count('bookmarks')).order_by('name')
    serializer_class = TagSerializer
    search_fields = ['name']
    ordering_fields = ['name']
    # A short reference list the shelf buttons need in full — don't paginate it.
    pagination_class = None
