import io
from dataclasses import dataclass

import clamd
from django.conf import settings
from PIL import Image, ImageOps, UnidentifiedImageError

from apps.identity.services import BusinessRuleError

MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024  # 5 Mo (§6.D / §9.3)

ALLOWED_IMAGE_MIMES = {"image/jpeg", "image/png"}
ALLOWED_ALL_MIMES = {"application/pdf", "image/jpeg", "image/png"}

EXT_BY_MIME = {
    "application/pdf": "pdf",
    "image/jpeg": "jpg",
    "image/png": "png",
}


@dataclass(frozen=True)
class SanitizedFile:
    content: bytes
    mime_type: str
    extension: str
    exif_stripped: bool


def detect_mime_from_signature(raw_bytes: bytes) -> str | None:
    """Vérifie le type réel par signature binaire (magic bytes), jamais par extension seule."""
    if raw_bytes.startswith(b"%PDF-"):
        return "application/pdf"
    if raw_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


def strip_image_metadata(raw_bytes: bytes, mime_type: str) -> bytes:
    """Ré-encode l'image sans métadonnées EXIF/GPS/XMP (RG-38)."""
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            transposed = ImageOps.exif_transpose(img)
            out = io.BytesIO()
            if mime_type == "image/jpeg":
                rgb = transposed.convert("RGB")
                rgb.save(out, format="JPEG", quality=90, optimize=True)
            else:
                mode = "RGBA" if transposed.mode in {"RGBA", "LA", "P"} else "RGB"
                rgba_or_rgb = transposed.convert(mode)
                rgba_or_rgb.save(out, format="PNG", optimize=True)
            return out.getvalue()
    except (UnidentifiedImageError, OSError) as exc:
        raise BusinessRuleError({"file": "Fichier image corrompu ou invalide."}) from exc


def scan_bytes_with_clamav(raw_bytes: bytes) -> bool:
    """Analyse antivirus via ClamAV. Retourne True si sain, False si infecté."""
    if not getattr(settings, "CLAMAV_ENABLED", False):
        return True
    try:
        cd = clamd.ClamdNetworkSocket(
            host=settings.CLAMAV_HOST,
            port=settings.CLAMAV_PORT,
            timeout=15,
        )
        result = cd.instream(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise BusinessRuleError({"file": "Service antivirus indisponible, téléversement bloqué par sécurité."}) from exc

    stream_status = result.get("stream") if isinstance(result, dict) else None
    if not stream_status or stream_status[0] == "FOUND":
        return False
    return stream_status[0] == "OK"


def validate_and_sanitize_upload(*, raw_bytes: bytes, is_incident: bool) -> SanitizedFile:
    if not raw_bytes:
        raise BusinessRuleError({"file": "Le fichier est vide."})
    if len(raw_bytes) > MAX_ATTACHMENT_BYTES:
        raise BusinessRuleError({"file": "La taille du fichier dépasse la limite autorisée de 5 Mo."})

    detected_mime = detect_mime_from_signature(raw_bytes)
    allowed = ALLOWED_IMAGE_MIMES if is_incident else ALLOWED_ALL_MIMES
    if detected_mime not in allowed:
        if is_incident:
            raise BusinessRuleError(
                {"file": "Seules les photos JPG et PNG sont acceptées sur un incident (RG-38)."}
            )
        raise BusinessRuleError({"file": "Format non autorisé. Seuls PDF, JPG et PNG sont acceptés."})

    exif_stripped = False
    clean_bytes = raw_bytes
    if detected_mime in ALLOWED_IMAGE_MIMES:
        clean_bytes = strip_image_metadata(raw_bytes, detected_mime)
        exif_stripped = True

    return SanitizedFile(
        content=clean_bytes,
        mime_type=detected_mime,
        extension=EXT_BY_MIME[detected_mime],
        exif_stripped=exif_stripped,
    )
