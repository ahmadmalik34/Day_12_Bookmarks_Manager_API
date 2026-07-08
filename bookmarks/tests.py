"""API smoke tests for the Day 12 ViewSet endpoints.

Each test pins one Day 12 concept: router-generated CRUD, the filter/search/
ordering backends, pagination, and the two custom @actions.
"""
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Bookmark, Tag


class BookmarkAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.python = Tag.objects.create(name='python', slug='python')
        cls.django = Tag.objects.create(name='django', slug='django')

        cls.b1 = Bookmark.objects.create(
            title='Django docs', url='https://www.djangoproject.com/',
            status='reading', is_favorite=True, clicks=10)
        cls.b1.tags.set([cls.python, cls.django])

        cls.b2 = Bookmark.objects.create(
            title='Python docs', url='https://docs.python.org/3/',
            status='unread', clicks=3)
        cls.b2.tags.set([cls.python])

    # ── Router-generated CRUD ──────────────────────────────────────
    def test_list_is_paginated(self):
        """DefaultRouter list route returns a PageNumberPagination envelope."""
        res = self.client.get('/api/bookmarks/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 2)
        self.assertIn('results', res.data)

    def test_domain_derived_on_create(self):
        """POST → the router's create route; domain is computed from url."""
        res = self.client.post('/api/bookmarks/', {
            'title': 'DRF', 'url': 'https://www.django-rest-framework.org/x',
            'status': 'unread', 'tag_ids': [self.django.id],
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['domain'], 'django-rest-framework.org')
        self.assertEqual(res.data['tags'][0]['slug'], 'django')

    def test_title_validation_rejected(self):
        res = self.client.post('/api/bookmarks/', {
            'title': 'X', 'url': 'https://example.com/',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('title', res.data)

    # ── Filter / search / ordering backends ────────────────────────
    def test_filter_by_tag_slug(self):
        res = self.client.get('/api/bookmarks/?tag=django')
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['results'][0]['title'], 'Django docs')

    def test_filter_by_favorite(self):
        res = self.client.get('/api/bookmarks/?is_favorite=true')
        self.assertEqual(res.data['count'], 1)

    def test_search_matches_title(self):
        res = self.client.get('/api/bookmarks/?search=Python')
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['results'][0]['title'], 'Python docs')

    def test_ordering_by_clicks(self):
        res = self.client.get('/api/bookmarks/?ordering=-clicks')
        titles = [b['title'] for b in res.data['results']]
        self.assertEqual(titles[0], 'Django docs')

    # ── Custom @actions ────────────────────────────────────────────
    def test_toggle_favorite_action(self):
        res = self.client.post(f'/api/bookmarks/{self.b2.id}/toggle_favorite/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data['is_favorite'])

    def test_bulk_delete_action(self):
        res = self.client.post('/api/bookmarks/bulk_delete/',
                               {'ids': [self.b1.id, self.b2.id]}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['deleted'], 2)
        self.assertEqual(Bookmark.objects.count(), 0)

    def test_bulk_delete_requires_ids(self):
        res = self.client.post('/api/bookmarks/bulk_delete/',
                               {'ids': []}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_stats_action(self):
        res = self.client.get('/api/bookmarks/stats/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['total'], 2)
        self.assertEqual(res.data['favorites'], 1)

    # ── Tag ViewSet has no update route (mixins, not ModelViewSet) ──
    def test_tag_update_not_allowed(self):
        res = self.client.patch(f'/api/tags/{self.python.id}/', {'name': 'py'},
                                format='json')
        self.assertEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
