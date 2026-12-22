from django.contrib import admin, messages
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from book.media_library import delete_media_item, list_media_items
from book.models import Book, Chapter, GalleryPage


class GalleryPageInline(admin.TabularInline):
    model = GalleryPage
    extra = 1
    fields = (
        "order",
        "image_top",
        "image_bottom",
        "video_top",
        "video_bottom",
    )
    show_change_link = True


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    change_form_template = "admin/book/book/change_form.html"
    fieldsets = (
        (
            "Borító",
            {
                "fields": (
                    "title",
                    "kicker",
                    "cover_text",
                    "cover_image",
                    "cover_video",
                    "inside_cover_text",
                )
            },
        ),
        (
            "Első oldal a fejezetek előtt",
            {
                "fields": ("intro_title", "intro_text"),
                "description": "Csak szöveges oldal a borító után, a fejezetek előtt.",
            },
        ),
    )

    def has_add_permission(self, request):
        return not Book.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        extra_context.update(
            {
                "media_items": [
                    item
                    for item in list_media_items()
                    if item.model_name == "book"
                ],
                "media_heading": "Feltöltött borító média",
                "media_help": "Itt törölheted a már feltöltött borító képet vagy videót.",
                "media_next": request.path,
            }
        )
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    change_form_template = "admin/book/chapter/change_form.html"
    list_display = ("order", "title", "is_published", "gallery_count")
    list_display_links = ("title",)
    list_editable = ("order", "is_published")
    search_fields = ("title",)
    ordering = ("order", "id")
    inlines = [GalleryPageInline]
    fieldsets = (
        (
            "Fejezet",
            {
                "fields": ("book", "title", "order", "is_published"),
                "description": "A könyvben csak a képes oldalak jelennek meg (lent az inline-ban).",
            },
        ),
    )

    @admin.display(description="Képes oldalak")
    def gallery_count(self, obj):
        return obj.gallery_pages.count()

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        extra_context.update(
            {
                "media_items": list_media_items(chapter_id=int(object_id)),
                "media_heading": "Feltöltött képek",
                "media_help": "A fejezet már feltöltött képei és videói. A Törlés gombbal eltávolíthatod őket a könyvből.",
                "media_next": request.path,
            }
        )
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(GalleryPage)
class GalleryPageAdmin(admin.ModelAdmin):
    list_display = ("chapter", "order", "preview_top", "preview_bottom")
    list_filter = ("chapter",)
    ordering = ("chapter__order", "order", "id")
    fields = (
        "chapter",
        "order",
        "image_top",
        "image_bottom",
        "video_top",
        "video_bottom",
    )

    @admin.display(description="Felső")
    def preview_top(self, obj):
        if not obj.image_top:
            return "—"
        return format_html(
            '<img src="{}" style="height:48px;width:72px;object-fit:cover;border-radius:4px;" />',
            obj.image_top.url,
        )

    @admin.display(description="Alsó")
    def preview_bottom(self, obj):
        if not obj.image_bottom:
            return "—"
        return format_html(
            '<img src="{}" style="height:48px;width:72px;object-fit:cover;border-radius:4px;" />',
            obj.image_bottom.url,
        )


def media_list_view(request):
    context = {
        **admin.site.each_context(request),
        "title": "Képek",
        "media_items": list_media_items(),
        "media_heading": "Feltöltött képek",
        "media_help": "Itt látod a könyvbe már feltöltött képeket és videókat. A Törlés gombbal eltávolíthatod őket.",
        "media_next": reverse("admin:book_media_list"),
    }
    return render(request, "admin/book/media_list.html", context)


@require_POST
def media_delete_view(request):
    key = request.POST.get("key", "")
    next_url = request.POST.get("next") or reverse("admin:book_media_list")
    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("admin:book_media_list")
    try:
        label = delete_media_item(key)
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Törölve: {label}")
    return redirect(next_url)


_original_get_urls = admin.site.get_urls
_original_get_app_list = admin.site.get_app_list


def _get_urls():
    custom = [
        path(
            "book/kepek/",
            admin.site.admin_view(media_list_view),
            name="book_media_list",
        ),
        path(
            "book/kepek/torles/",
            admin.site.admin_view(media_delete_view),
            name="book_media_delete",
        ),
    ]
    return custom + _original_get_urls()


def _get_app_list(request, app_label=None):
    app_list = _original_get_app_list(request, app_label)
    media_item = {
        "name": "Képek",
        "object_name": "UploadedMedia",
        "admin_url": reverse("admin:book_media_list"),
        "view_only": True,
        "perms": {
            "add": False,
            "change": True,
            "delete": True,
            "view": True,
        },
    }
    for app in app_list:
        if app.get("app_label") == "book":
            app["models"].insert(0, media_item)
            break
    return app_list


admin.site.get_urls = _get_urls
admin.site.get_app_list = _get_app_list

admin.site.site_header = "Kari admin"
admin.site.site_title = "Kari"
admin.site.index_title = "Fejezetek és média kezelése"
