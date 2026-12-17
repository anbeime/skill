"""OpenMontage tools."""

import mimetypes as _mimetypes

# Before Python 3.13, mimetypes on Windows builds its table from the registry, which
# can lack these media types, so guess_type() returns None and callers fall back to a
# wrong type such as image/png for a WebP file (#1021). Register only what is missing.
_MEDIA_TYPES = {
    ".webp": "image/webp",
    ".avif": "image/avif",
    ".m4a": "audio/mp4",
    ".webm": "video/webm",
    ".flac": "audio/flac",
}


def _register_missing_media_types() -> None:
    for extension, media_type in _MEDIA_TYPES.items():
        if _mimetypes.guess_type("file" + extension)[0] is None:
            _mimetypes.add_type(media_type, extension)


_register_missing_media_types()
