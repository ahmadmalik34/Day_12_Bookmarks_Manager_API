"""django-filter FilterSet for bookmarks.

`filterset_fields` on a ViewSet is the quick path, but it only does exact
matches. A dedicated FilterSet is the real tool: it lets us name each query
param, pick its lookup, and mix in filters that aren't plain model fields —
here, filtering by a tag's *slug* across the m2m, and a `since` date cutoff.

Exposed query params:
    ?domain=github.com       exact host
    ?tag=python              bookmarks carrying the tag with this slug
    ?status=unread           choice field
    ?is_favorite=true        boolean
    ?since=2026-01-01        created on/after this date
"""
import django_filters as filters

from .models import Bookmark


class BookmarkFilter(filters.FilterSet):
    # Filter across the m2m by the related Tag's slug, not its id — friendlier
    # URLs (?tag=python) and exactly what the front-end shelf buttons send.
    tag = filters.CharFilter(field_name='tags__slug', lookup_expr='iexact')
    domain = filters.CharFilter(field_name='domain', lookup_expr='iexact')
    since = filters.DateFilter(field_name='created', lookup_expr='date__gte')

    class Meta:
        model = Bookmark
        fields = ['tag', 'domain', 'status', 'is_favorite', 'since']
