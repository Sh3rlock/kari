"""
URL configuration for kari project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.contrib import admin
from django.urls import path

from book.views import book_view

urlpatterns = [
    path('', book_view, name='book'),
    path('admin/', admin.site.urls),
]

# User uploads (cover/chapter images & videos). WhiteNoise only serves STATIC.
# django.conf.urls.static.static() is a no-op when DEBUG is False, so always
# expose MEDIA_ROOT explicitly (use a Railway volume so files survive redeploys).
if settings.MEDIA_ROOT:
    from django.urls import re_path
    from django.views.static import serve

    _media_prefix = settings.MEDIA_URL.lstrip("/")
    if not _media_prefix.endswith("/"):
        _media_prefix += "/"
    urlpatterns += [
        re_path(
            rf"^{_media_prefix}(?P<path>.*)$",
            serve,
            {"document_root": str(settings.MEDIA_ROOT)},
        ),
    ]
