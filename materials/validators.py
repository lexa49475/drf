from urllib.parse import urlparse

from rest_framework import serializers


def validate_url(value):
    url = urlparse(value)
    host = (url.hostname or "").lower()

    if url.scheme not in ("http", "https"):
        raise serializers.ValidationError(
            "Ссылка должна начинаться с http:// или https://"
        )

    if host != "youtube.com" and not host.endswith(".youtube.com"):
        raise serializers.ValidationError("Ссылка должна вести на youtube.com")
