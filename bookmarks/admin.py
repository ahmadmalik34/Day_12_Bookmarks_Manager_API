from django.contrib import admin

from .models import Bookmark, Tag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']


@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ['title', 'domain', 'status', 'is_favorite', 'clicks', 'created']
    list_filter = ['status', 'is_favorite', 'tags']
    search_fields = ['title', 'description', 'domain']
    filter_horizontal = ['tags']
    readonly_fields = ['domain', 'clicks', 'created', 'updated']
