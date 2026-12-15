from django.contrib import admin
from django.utils.html import format_html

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


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ("order", "title", "is_published", "gallery_count", "opener_preview")
    list_display_links = ("title",)
    list_editable = ("order", "is_published")
    search_fields = ("title", "opener_text")
    ordering = ("order", "id")
    inlines = [GalleryPageInline]
    fieldsets = (
        (
            "Fejezet",
            {
                "fields": ("book", "title", "order", "is_published"),
            },
        ),
        (
            "Fejezetnyitó oldal",
            {
                "fields": ("opener_image", "opener_video", "opener_text"),
                "description": "Az első oldal: felül kép vagy videó, alatta a szöveg.",
            },
        ),
    )

    @admin.display(description="Képes oldalak")
    def gallery_count(self, obj):
        return obj.gallery_pages.count()

    @admin.display(description="Nyitó kép")
    def opener_preview(self, obj):
        if not obj.opener_image:
            return "—"
        return format_html(
            '<img src="{}" style="height:48px;width:72px;object-fit:cover;border-radius:4px;" />',
            obj.opener_image.url,
        )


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


admin.site.site_header = "Kari admin"
admin.site.site_title = "Kari"
admin.site.index_title = "Fejezetek és média kezelése"
