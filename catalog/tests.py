from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Book, Category


class SmokeTests(TestCase):
    def setUp(self):
        fiction = Category.objects.create(name="Fiction", slug="fiction")
        Book.objects.create(
            title="The Test Book", author="A. Author", isbn="9780000000001",
            category=fiction, price=Decimal("24.99"), stock=3,
        )

    def test_home_lists_books(self):
        response = self.client.get(reverse("catalog:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The Test Book")

    def test_search_by_author(self):
        response = self.client.get(reverse("catalog:home"), {"q": "A. Author"})
        self.assertContains(response, "The Test Book")
        response = self.client.get(reverse("catalog:home"), {"q": "no such book"})
        self.assertNotContains(response, "The Test Book")
        self.assertContains(response, "No books found")

    def test_book_detail(self):
        book = Book.objects.get()
        response = self.client.get(reverse("catalog:book_detail", args=[book.id]))
        self.assertContains(response, "24.99")

    def test_health_check(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")
