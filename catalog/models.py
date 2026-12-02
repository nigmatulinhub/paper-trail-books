from django.core.validators import MinValueValidator
from django.db import models


class Category(models.Model):
    """A shelf in the shop, e.g. Fiction or Children's. Customers browse by it (R1)."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, help_text="Used in the web address, e.g. 'science-fiction'.")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Book(models.Model):
    """A title for sale. Searched by title or author (R1), managed by admins (R4)."""

    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    isbn = models.CharField("ISBN", max_length=13, unique=True, help_text="13-digit ISBN without dashes.")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="books")
    price = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(0)])
    stock = models.PositiveIntegerField(default=0, help_text="Copies available to sell.")
    description = models.TextField(blank=True)
    # Stored in the private S3 bucket on AWS, in ./media on a laptop.
    cover = models.ImageField(upload_to="covers/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} by {self.author}"

    @property
    def in_stock(self):
        return self.stock > 0
