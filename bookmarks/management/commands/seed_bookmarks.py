"""Seed the manager with a realistic developer's bookmark collection.

Run: `python manage.py seed_bookmarks`  (add --fresh to wipe first).
Spread across many domains, tags and statuses so the Day 12 filtering,
search and ordering all have something to bite on.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from bookmarks.models import Bookmark, Tag

TAGS = [
    'python', 'django', 'javascript', 'css', 'devops',
    'career', 'reading', 'ai', 'databases', 'tools',
]

# (title, url, status, is_favorite, clicks, days_ago, [tags], description)
BOOKMARKS = [
    ('DRF ViewSets & Routers guide', 'https://www.django-rest-framework.org/api-guide/viewsets/',
     'reading', True, 41, 1, ['django', 'python'],
     'The official reference for ViewSets — exactly what today was about.'),
    ('django-filter documentation', 'https://django-filter.readthedocs.io/en/stable/',
     'reading', True, 33, 1, ['django', 'python', 'tools'],
     'FilterSet fields, lookups and the DRF integration backend.'),
    ('Classy Class-Based Views', 'https://ccbv.co.uk/',
     'unread', True, 12, 3, ['django', 'python'],
     'Every attribute and method of Django CBVs, laid out visually.'),
    ('Real Python — Django tutorials', 'https://realpython.com/tutorials/django/',
     'unread', False, 7, 5, ['django', 'python', 'reading'],
     'Deep, well-edited tutorials that go past the docs.'),
    ('MDN Web Docs', 'https://developer.mozilla.org/',
     'reading', True, 88, 8, ['javascript', 'css'],
     'The reference for anything that runs in a browser.'),
    ('CSS Tricks — A Complete Guide to Flexbox', 'https://css-tricks.com/snippets/css/a-guide-to-flexbox/',
     'archived', False, 54, 40, ['css'],
     'The flexbox cheatsheet everyone has open in a tab.'),
    ('Grid by Example', 'https://gridbyexample.com/',
     'unread', False, 3, 30, ['css'],
     'Rachel Andrew’s CSS Grid pattern library.'),
    ('PostgreSQL Documentation', 'https://www.postgresql.org/docs/',
     'unread', False, 9, 20, ['databases', 'devops'],
     'The manual — dense, but the source of truth for Postgres.'),
    ('Use The Index, Luke', 'https://use-the-index-luke.com/',
     'reading', True, 22, 14, ['databases'],
     'A brilliant, free book on how database indexes actually work.'),
    ('The Twelve-Factor App', 'https://12factor.net/',
     'archived', True, 31, 60, ['devops', 'career'],
     'The canonical checklist for building deployable services.'),
    ('Docker — Getting Started', 'https://docs.docker.com/get-started/',
     'unread', False, 5, 25, ['devops', 'tools'],
     'Containers from zero — images, volumes, compose.'),
    ('GitHub — Trending repositories', 'https://github.com/trending',
     'reading', False, 64, 2, ['tools'],
     'What the open-source world is starring this week.'),
    ('Stack Overflow — Django tag', 'https://stackoverflow.com/questions/tagged/django',
     'reading', False, 120, 2, ['django', 'python'],
     'Where half of every developer’s answers actually come from.'),
    ('Anthropic — Claude docs', 'https://docs.anthropic.com/',
     'reading', True, 47, 4, ['ai', 'tools'],
     'API reference for building with Claude models.'),
    ('The Pragmatic Engineer', 'https://blog.pragmaticengineer.com/',
     'unread', True, 18, 10, ['career', 'reading'],
     'Gergely Orosz on engineering careers and big-tech practices.',),
    ('levels.fyi', 'https://www.levels.fyi/',
     'unread', False, 26, 12, ['career'],
     'Compensation data — useful when it’s offer season.'),
    ('Refactoring Guru — Design Patterns', 'https://refactoring.guru/design-patterns',
     'unread', False, 15, 18, ['reading', 'python'],
     'Design patterns explained with clear diagrams and code.'),
    ('Python 3 — What’s New', 'https://docs.python.org/3/whatsnew/',
     'unread', False, 11, 9, ['python'],
     'Release notes — the fastest way to keep current with the language.'),
    ('Regex101', 'https://regex101.com/',
     'archived', False, 73, 50, ['tools', 'javascript'],
     'Build and debug regular expressions with a live explainer.'),
    ('Excalidraw', 'https://excalidraw.com/',
     'reading', True, 39, 6, ['tools'],
     'Hand-drawn-style whiteboarding for architecture sketches.'),
    ('Full Stack Python', 'https://www.fullstackpython.com/',
     'unread', False, 8, 22, ['python', 'devops', 'reading'],
     'A map of the whole Python deployment landscape.'),
    ('Django Best Practices — Two Scoops', 'https://www.feldroy.com/books/two-scoops-of-django-3-x',
     'unread', True, 6, 15, ['django', 'reading'],
     'The community’s favourite opinionated Django guide.'),
]


class Command(BaseCommand):
    help = 'Populate the manager with sample tags and bookmarks.'

    def add_arguments(self, parser):
        parser.add_argument('--fresh', action='store_true',
                            help='Delete existing bookmarks/tags first.')

    def handle(self, *args, **options):
        if options['fresh']:
            Bookmark.objects.all().delete()
            Tag.objects.all().delete()
            self.stdout.write(self.style.WARNING('Cleared existing data.'))

        tags = {}
        for name in TAGS:
            tag, _ = Tag.objects.get_or_create(
                name=name, defaults={'slug': slugify(name)})
            tags[name] = tag

        now = timezone.now()
        created = 0
        for (title, url, status, fav, clicks, days_ago,
             tag_names, desc) in BOOKMARKS:
            bookmark, made = Bookmark.objects.get_or_create(
                url=url,
                defaults=dict(
                    title=title, status=status, is_favorite=fav,
                    clicks=clicks, description=desc,
                ),
            )
            if made:
                bookmark.tags.set(tags[n] for n in tag_names)
                # Backdate `created` so the ordering/`since` filters have range.
                Bookmark.objects.filter(pk=bookmark.pk).update(
                    created=now - timedelta(days=days_ago))
                created += 1

        self.stdout.write(self.style.SUCCESS(
            f'Manager ready — {Tag.objects.count()} tags, '
            f'{Bookmark.objects.count()} bookmarks ({created} new).'))
