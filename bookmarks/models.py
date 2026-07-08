"""Domain models for the Bookmarks Manager.

A `Bookmark` is one saved link. `Tag` is a simple label with a many-to-many
back to bookmarks — the pair gives us everything the Day 12 filtering story
needs: an exact field to filter on (`domain`, `is_favorite`), a related field
to filter across (`tags`), a text field to search (`title`, `description`),
and a couple of date/number fields to order by.
"""
from urllib.parse import urlparse

from django.db import models


class Tag(models.Model):
    name = models.CharField(max_length=40, unique=True)
    slug = models.SlugField(max_length=50, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Bookmark(models.Model):
    class Status(models.TextChoices):
        UNREAD = 'unread', 'Unread'
        READING = 'reading', 'Reading'
        ARCHIVED = 'archived', 'Archived'

    title = models.CharField(max_length=200)
    url = models.URLField(max_length=500)
    # Denormalised host (e.g. "github.com") — filled in on save so the API can
    # filter by domain with a cheap exact match instead of parsing URLs live.
    domain = models.CharField(max_length=120, blank=True, db_index=True)
    description = models.TextField(blank=True)
    tags = models.ManyToManyField(Tag, related_name='bookmarks', blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.UNREAD)
    is_favorite = models.BooleanField(default=False)
    clicks = models.PositiveIntegerField(default=0)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        """Keep `domain` in sync with `url` every time we persist."""
        self.domain = self.host_from_url(self.url)
        super().save(*args, **kwargs)

    @staticmethod
    def host_from_url(url):
        """"https://www.github.com/x" → "github.com" (www. stripped)."""
        host = urlparse(url).netloc.lower()
        return host[4:] if host.startswith('www.') else host
