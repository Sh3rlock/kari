"""Compress uploaded images and videos for web delivery."""
from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from django.db.models.fields.files import FieldFile
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

IMAGE_MAX_SIDE = 1600
IMAGE_JPEG_QUALITY = 82
VIDEO_MAX_WIDTH = 1280
VIDEO_CRF = 28

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv"}

IMAGE_FIELDS = {
    "Book": ("cover_image",),
    "Chapter": ("opener_image",),
    "GalleryPage": ("image_top", "image_bottom"),
}

VIDEO_FIELDS = {
    "Book": ("cover_video",),
    "Chapter": ("opener_video",),
    "GalleryPage": ("video_top", "video_bottom"),
}


def _field_changed(instance, field_name: str) -> bool:
    field: FieldFile = getattr(instance, field_name)
    if not field or not getattr(field, "name", None):
        return False
    if not instance.pk:
        return True
    try:
        previous = (
            type(instance)
            .objects.filter(pk=instance.pk)
            .values_list(field_name, flat=True)
            .first()
        )
    except Exception:
        return True
    return previous != field.name


def optimize_image_field(instance, field_name: str) -> None:
    if not _field_changed(instance, field_name):
        return
    field: FieldFile = getattr(instance, field_name)
    if not field:
        return

    name = Path(field.name).name
    suffix = Path(name).suffix.lower()

    try:
        field.open("rb")
        raw = field.read()
        field.close()
    except Exception:
        logger.exception("Could not read image field %s", field_name)
        return

    try:
        image = Image.open(BytesIO(raw))
        image = ImageOps.exif_transpose(image)
    except Exception:
        logger.exception("Could not open image for %s", field_name)
        return

    width, height = image.size
    longest = max(width, height)
    if longest > IMAGE_MAX_SIDE:
        scale = IMAGE_MAX_SIDE / float(longest)
        image = image.resize(
            (max(1, int(width * scale)), max(1, int(height * scale))),
            Image.Resampling.LANCZOS,
        )

    has_alpha = image.mode in {"RGBA", "LA"} or (
        image.mode == "P" and "transparency" in image.info
    )
    buffer = BytesIO()
    original_stem = Path(name).stem

    if has_alpha:
        if image.mode != "RGBA":
            image = image.convert("RGBA")
        out_name = f"{original_stem}.png"
        image.save(buffer, format="PNG", optimize=True)
    else:
        if image.mode != "RGB":
            image = image.convert("RGB")
        out_name = f"{original_stem}.jpg"
        image.save(
            buffer,
            format="JPEG",
            quality=IMAGE_JPEG_QUALITY,
            optimize=True,
            progressive=True,
        )

    data = buffer.getvalue()
    if len(data) >= len(raw) and longest <= IMAGE_MAX_SIDE and suffix in {".jpg", ".jpeg"}:
        return

    field.save(out_name, ContentFile(data), save=False)


def optimize_video_field(instance, field_name: str) -> None:
    if not _field_changed(instance, field_name):
        return
    field: FieldFile = getattr(instance, field_name)
    if not field:
        return

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        logger.warning("ffmpeg not found; skipping video optimize for %s", field_name)
        return

    name = Path(field.name).name
    suffix = Path(name).suffix.lower() or ".mp4"

    try:
        field.open("rb")
        raw = field.read()
        field.close()
    except Exception:
        logger.exception("Could not read video field %s", field_name)
        return

    with tempfile.TemporaryDirectory(prefix="kari-video-") as tmp:
        src = Path(tmp) / f"input{suffix}"
        dst = Path(tmp) / "output.mp4"
        src.write_bytes(raw)
        cmd = [
            ffmpeg,
            "-y",
            "-i",
            str(src),
            "-vf",
            f"scale='min({VIDEO_MAX_WIDTH},iw)':-2",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            str(VIDEO_CRF),
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            "-pix_fmt",
            "yuv420p",
            str(dst),
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=180)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            logger.warning("Video optimize failed for %s: %s", field_name, exc)
            return

        if not dst.exists():
            return
        data = dst.read_bytes()
        if not data:
            return
        if len(data) >= len(raw) * 0.98:
            return
        out_name = f"{Path(name).stem}.mp4"
        field.save(out_name, ContentFile(data), save=False)


def optimize_instance_media(instance) -> None:
    model_name = type(instance).__name__
    for field_name in IMAGE_FIELDS.get(model_name, ()):
        try:
            optimize_image_field(instance, field_name)
        except Exception:
            logger.exception("Image optimize failed: %s.%s", model_name, field_name)
    for field_name in VIDEO_FIELDS.get(model_name, ()):
        try:
            optimize_video_field(instance, field_name)
        except Exception:
            logger.exception("Video optimize failed: %s.%s", model_name, field_name)
