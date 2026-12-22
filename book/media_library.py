"""Collect uploaded book media so admin can list and delete it."""
from __future__ import annotations

from dataclasses import dataclass

from django.urls import reverse

from book.models import Book, Chapter, GalleryPage

IMAGE_FIELDS = {
    Book: ("cover_image",),
    Chapter: ("opener_image",),
    GalleryPage: ("image_top", "image_bottom"),
}

VIDEO_FIELDS = {
    Book: ("cover_video",),
    Chapter: ("opener_video",),
    GalleryPage: ("video_top", "video_bottom"),
}

FIELD_LABELS = {
    "cover_image": "Borító kép",
    "cover_video": "Borító videó",
    "opener_image": "Fejezetnyitó kép",
    "opener_video": "Fejezetnyitó videó",
    "image_top": "Felső kép",
    "image_bottom": "Alsó kép",
    "video_top": "Felső videó",
    "video_bottom": "Alsó videó",
}


@dataclass(frozen=True)
class MediaItem:
    key: str
    kind: str
    url: str
    name: str
    label: str
    location: str
    model_name: str
    pk: int
    field: str
    edit_url: str


def _file_url(field) -> str | None:
    if not field:
        return None
    try:
        return field.url
    except ValueError:
        return None


def _item_key(instance, field_name: str) -> str:
    return f"{instance._meta.model_name}:{instance.pk}:{field_name}"


def _edit_url(instance) -> str:
    opts = instance._meta
    return reverse(
        f"admin:{opts.app_label}_{opts.model_name}_change",
        args=[instance.pk],
    )


def _location(instance, field_name: str) -> str:
    label = FIELD_LABELS.get(field_name, field_name)
    if isinstance(instance, Book):
        return f"Könyv · {label}"
    if isinstance(instance, Chapter):
        return f"{instance.title} · {label}"
    if isinstance(instance, GalleryPage):
        page_no = instance.order or instance.pk
        return f"{instance.chapter.title} · oldal {page_no} · {label}"
    return label


def _collect_from(instance, chapter_id: int | None = None) -> list[MediaItem]:
    if chapter_id is not None:
        if isinstance(instance, Chapter) and instance.pk != chapter_id:
            return []
        if isinstance(instance, GalleryPage) and instance.chapter_id != chapter_id:
            return []
        if isinstance(instance, Book):
            return []

    items: list[MediaItem] = []
    model = type(instance)
    for kind, fields in (("image", IMAGE_FIELDS), ("video", VIDEO_FIELDS)):
        for field_name in fields.get(model, ()):
            field = getattr(instance, field_name)
            url = _file_url(field)
            if not url:
                continue
            items.append(
                MediaItem(
                    key=_item_key(instance, field_name),
                    kind=kind,
                    url=url,
                    name=field.name.rsplit("/", 1)[-1],
                    label=FIELD_LABELS.get(field_name, field_name),
                    location=_location(instance, field_name),
                    model_name=instance._meta.model_name,
                    pk=instance.pk,
                    field=field_name,
                    edit_url=_edit_url(instance),
                )
            )
    return items


def list_media_items(*, chapter_id: int | None = None) -> list[MediaItem]:
    items: list[MediaItem] = []
    book = Book.objects.filter(pk=1).first()
    if book:
        items.extend(_collect_from(book, chapter_id=chapter_id))

    chapters = Chapter.objects.select_related("book").order_by("order", "id")
    if chapter_id is not None:
        chapters = chapters.filter(pk=chapter_id)
    for chapter in chapters:
        items.extend(_collect_from(chapter, chapter_id=chapter_id))

    pages = GalleryPage.objects.select_related("chapter").order_by(
        "chapter__order", "order", "id"
    )
    if chapter_id is not None:
        pages = pages.filter(chapter_id=chapter_id)
    for page in pages:
        items.extend(_collect_from(page, chapter_id=chapter_id))
    return items


def _parse_key(key: str) -> tuple[str, int, str]:
    try:
        model_name, pk_text, field_name = key.split(":")
        pk = int(pk_text)
    except (TypeError, ValueError) as exc:
        raise ValueError("Érvénytelen média azonosító.") from exc
    allowed = {
        "book": set(IMAGE_FIELDS[Book] + VIDEO_FIELDS[Book]),
        "chapter": set(IMAGE_FIELDS[Chapter] + VIDEO_FIELDS[Chapter]),
        "gallerypage": set(IMAGE_FIELDS[GalleryPage] + VIDEO_FIELDS[GalleryPage]),
    }
    if model_name not in allowed or field_name not in allowed[model_name]:
        raise ValueError("Érvénytelen média azonosító.")
    return model_name, pk, field_name


def _get_instance(model_name: str, pk: int):
    mapping = {
        "book": Book,
        "chapter": Chapter,
        "gallerypage": GalleryPage,
    }
    model = mapping[model_name]
    try:
        return model.objects.get(pk=pk)
    except model.DoesNotExist as exc:
        raise ValueError("A média már nem található.") from exc


def delete_media_item(key: str) -> str:
    """Clear the model field, delete the stored file, and drop empty gallery pages."""
    model_name, pk, field_name = _parse_key(key)
    instance = _get_instance(model_name, pk)
    field = getattr(instance, field_name)
    if not field:
        raise ValueError("A média már nem található.")

    label = _location(instance, field_name)
    field.delete(save=False)
    setattr(instance, field_name, "")

    if isinstance(instance, GalleryPage) and not instance.has_media:
        instance.delete()
    else:
        instance.save()
    return label
