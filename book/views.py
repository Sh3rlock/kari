from django.shortcuts import render

from book.pages import get_book


def book_view(request):
    """Open the book on its cover."""
    return render(request, "book/book.html", {"book": get_book()})
