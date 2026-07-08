"""DRF serializers for the Bookmarks Manager.

Day 11 was about serializers, so Day 12 keeps them lean and reuses the same
patterns — the new material lives in the ViewSets and filters, not here. The
one thing worth noticing: the read/write split for tags.

  • reading a bookmark returns a nested list of `{id, name, slug}` tag objects;
  • writing one accepts a flat `tag_ids` list (`PrimaryKeyRelatedField`,
    many=True, source='tags', write_only) so clients never build nested JSON.
"""
from rest_framework import serializers

from .models import Bookmark, Tag


class TagSerializer(serializers.ModelSerializer):
    bookmark_count = serializers.IntegerField(
        source='bookmarks.count', read_only=True)

    class Meta:
        model = Tag
        fields = ['id', 'name', 'slug', 'bookmark_count']


class BookmarkSerializer(serializers.ModelSerializer):
    # READ side — the whole tag object rides along, nested.
    tags = TagSerializer(many=True, read_only=True)

    # WRITE side — clients send a list of tag ids; source='tags' maps them
    # back onto the m2m and write_only keeps them out of the response.
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(), source='tags',
        many=True, write_only=True, required=False)

    # `source=` on a model method — turns "unread" into "Unread".
    status_display = serializers.CharField(
        source='get_status_display', read_only=True)

    class Meta:
        model = Bookmark
        fields = [
            'id', 'title', 'url', 'domain', 'description',
            'tags', 'tag_ids', 'status', 'status_display',
            'is_favorite', 'clicks', 'created', 'updated',
        ]
        # `domain` is derived from `url` on save — never trust a client value.
        read_only_fields = ['domain', 'clicks', 'created', 'updated']

    def validate_title(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError(
                'Give the bookmark a title of at least 2 characters.')
        return value
