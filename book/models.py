from django.db import models

from book.media_optimize import optimize_instance_media


class Book(models.Model):
    title = models.CharField("Cím", max_length=120, default="Boldog karácsonyt")
    kicker = models.CharField("Alcím a borítón", max_length=120, default="Karácsonyi könyv")
    cover_text = models.TextField(
        "Borító szöveg",
        default="Fejezetek közös fényekről és közös telekről.",
    )
    cover_image = models.ImageField("Borító kép", upload_to="cover/", blank=True)
    cover_video = models.FileField(
        "Borító videó",
        upload_to="cover/",
        blank=True,
        help_text="Ha van videó, az élvez elsőbbséget a borító kép helyett. H.264 MP4 ajánlott (böngészőben biztosan lejátszható).",
    )
    inside_cover_text = models.CharField(
        "Belső borító szöveg",
        max_length=200,
        default="Egy fény, csak neked hagyva.",
    )
    intro_title = models.CharField(
        "Első oldal címe",
        max_length=200,
        blank=True,
        help_text="A borító utáni, csak szöveges oldal címe. Üresen hagyható.",
    )
    intro_text = models.TextField(
        "Első oldal szövege",
        blank=True,
        default=(
            "Kedves Olvasó!\n\n"
            "Ez a könyv közös emlékeinkből született: fényekből, "
            "nevetésből és azokból a csendes percekből, amikor "
            "együtt voltunk."
        ),
        help_text="A borító utáni oldal, a fejezetek előtt. Csak szöveg jelenik meg rajta.",
    )

    class Meta:
        verbose_name = "Könyv"
        verbose_name_plural = "Könyv"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.pk = 1
        optimize_instance_media(self)
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls):
        book, _ = cls.objects.get_or_create(pk=1)
        return book


class Chapter(models.Model):
    book = models.ForeignKey(
        Book,
        related_name="chapters",
        on_delete=models.CASCADE,
        verbose_name="Könyv",
    )
    title = models.CharField("Fejezet címe", max_length=200)
    order = models.PositiveIntegerField("Sorrend", default=0)
    opener_text = models.TextField("Fejezetnyitó szöveg", blank=True)
    opener_image = models.ImageField(
        "Fejezetnyitó kép",
        upload_to="chapters/opener/",
        blank=True,
        help_text="Az első oldal képe felül, alatta a szöveg.",
    )
    opener_video = models.FileField(
        "Fejezetnyitó videó",
        upload_to="chapters/opener/",
        blank=True,
        help_text="Ha van videó, az élvez elsőbbséget a kép helyett.",
    )
    is_published = models.BooleanField("Publikálva", default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Fejezet"
        verbose_name_plural = "Fejezetek"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        optimize_instance_media(self)
        super().save(*args, **kwargs)


class GalleryPage(models.Model):
    chapter = models.ForeignKey(
        Chapter,
        related_name="gallery_pages",
        on_delete=models.CASCADE,
        verbose_name="Fejezet",
    )
    order = models.PositiveIntegerField("Sorrend", default=0)
    image_top = models.ImageField(
        "Felső kép",
        upload_to="chapters/gallery/",
        blank=True,
    )
    image_bottom = models.ImageField(
        "Alsó kép",
        upload_to="chapters/gallery/",
        blank=True,
    )
    video_top = models.FileField(
        "Felső videó",
        upload_to="chapters/gallery/",
        blank=True,
    )
    video_bottom = models.FileField(
        "Alsó videó",
        upload_to="chapters/gallery/",
        blank=True,
    )

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Képes oldal"
        verbose_name_plural = "Képes oldalak"

    def __str__(self):
        return f"{self.chapter.title} · oldal {self.order or self.pk}"

    def save(self, *args, **kwargs):
        optimize_instance_media(self)
        super().save(*args, **kwargs)

    @property
    def has_media(self):
        return any(
            (
                self.image_top,
                self.image_bottom,
                self.video_top,
                self.video_bottom,
            )
        )
