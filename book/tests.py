from io import BytesIO

import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from book.media_library import delete_media_item, list_media_items
from book.models import Book, Chapter, GalleryPage


def _jpeg_file(name="photo.jpg"):
    buffer = BytesIO()
    Image.new("RGB", (40, 30), color=(180, 40, 40)).save(buffer, format="JPEG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(prefix="kari-media-tests-"))
class MediaLibraryAdminTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_superuser(
            "admin", "admin@example.com", "password"
        )
        self.client.force_login(self.user)
        self.book = Book.get_solo()
        self.chapter = Chapter.objects.create(
            book=self.book, title="Teszt fejezet", order=1
        )
        self.page = GalleryPage.objects.create(
            chapter=self.chapter,
            order=1,
            image_top=_jpeg_file("top.jpg"),
        )

    def test_media_list_page_shows_uploaded_image(self):
        response = self.client.get(reverse("admin:book_media_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Feltöltött képek")
        self.assertContains(response, "Törlés")
        self.assertContains(response, self.page.image_top.url)

    def test_chapter_change_page_shows_image_list(self):
        response = self.client.get(
            reverse("admin:book_chapter_change", args=[self.chapter.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Feltöltött képek")
        self.assertContains(response, self.page.image_top.url)

    def test_delete_removes_image_and_empty_gallery_page(self):
        key = f"gallerypage:{self.page.pk}:image_top"
        stored_name = self.page.image_top.name
        response = self.client.post(
            reverse("admin:book_media_delete"),
            {"key": key, "next": reverse("admin:book_media_list")},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(GalleryPage.objects.filter(pk=self.page.pk).exists())
        self.assertFalse(
            GalleryPage.image_top.field.storage.exists(stored_name)
        )
        self.assertEqual(list_media_items(), [])

    def test_delete_keeps_gallery_page_when_other_media_remains(self):
        self.page.image_bottom = _jpeg_file("bottom.jpg")
        self.page.save()
        delete_media_item(f"gallerypage:{self.page.pk}:image_top")
        self.page.refresh_from_db()
        self.assertFalse(self.page.image_top)
        self.assertTrue(self.page.image_bottom)
