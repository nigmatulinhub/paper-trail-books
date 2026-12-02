from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Book, Category


def home(request):
    """Shop front page: all books, or the books matching a search or a category (R1)."""
    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "")

    books = Book.objects.all()
    if query:
        books = books.filter(Q(title__icontains=query) | Q(author__icontains=query) | Q(isbn__icontains=query))
    if category_slug:
        books = books.filter(category__slug=category_slug)

    return render(request, "catalog/home.html", {
        "books": books,
        "categories": Category.objects.all(),
        "query": query,
        "category_slug": category_slug,
    })


def book_detail(request, book_id):
    """One book with its description, price, stock and an Add to cart button."""
    book = get_object_or_404(Book, id=book_id)
    return render(request, "catalog/book_detail.html", {"book": book})
