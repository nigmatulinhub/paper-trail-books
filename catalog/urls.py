from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.home, name="home"),
    path("book/<int:book_id>/", views.book_detail, name="book_detail"),
]
