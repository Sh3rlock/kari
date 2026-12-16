from book.models import Book, Chapter


def _file_url(field):
    if not field:
        return None
    try:
        return field.url
    except ValueError:
        return None


def _blank_media():
    return {
        "image_url": None,
        "video_url": None,
        "image_top_url": None,
        "video_top_url": None,
        "image_bottom_url": None,
        "video_bottom_url": None,
    }


def get_book():
    """A könyv oldalai az adminban szerkesztett tartalomból."""
    book = Book.get_solo()
    cover_video = _file_url(book.cover_video)
    pages = [
        {
            "kind": "cover",
            "title": book.title,
            "kicker": book.kicker,
            "text": book.cover_text,
            "inside_cover_text": book.inside_cover_text,
            **_blank_media(),
            "image_url": None if cover_video else _file_url(book.cover_image),
            "video_url": cover_video,
        }
    ]

    if book.intro_text.strip():
        intro_text = book.intro_text.strip()
        pages.append(
            {
                "kind": "intro",
                "title": book.intro_title.strip(),
                "text": intro_text,
                "paragraphs": [
                    part.strip()
                    for part in intro_text.replace("\r\n", "\n").split("\n")
                    if part.strip()
                ],
                "inside_cover_text": None,
                **_blank_media(),
            }
        )

    chapters = (
        Chapter.objects.filter(book=book, is_published=True)
        .prefetch_related("gallery_pages")
        .order_by("order", "id")
    )

    for chapter in chapters:
        opener_video = _file_url(chapter.opener_video)
        pages.append(
            {
                "kind": "chapter",
                "title": chapter.title,
                "text": chapter.opener_text,
                "inside_cover_text": None,
                **_blank_media(),
                "image_url": None if opener_video else _file_url(chapter.opener_image),
                "video_url": opener_video,
            }
        )

        for gallery in chapter.gallery_pages.all():
            if not gallery.has_media:
                continue
            top_video = _file_url(gallery.video_top)
            bottom_video = _file_url(gallery.video_bottom)
            pages.append(
                {
                    "kind": "gallery",
                    "title": chapter.title,
                    "text": "",
                    "inside_cover_text": None,
                    **_blank_media(),
                    "image_top_url": None if top_video else _file_url(gallery.image_top),
                    "video_top_url": top_video,
                    "image_bottom_url": None
                    if bottom_video
                    else _file_url(gallery.image_bottom),
                    "video_bottom_url": bottom_video,
                }
            )

    return {
        "title": book.title,
        "pages": pages,
    }
