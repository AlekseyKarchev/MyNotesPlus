# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
from urllib.parse import urlparse


class VideoLink:
    """Which links we may open for a transcript: only YouTube and Facebook. Anything else (an address inside your own
    network, a file:// path ...) is refused, so the server can never be used to fetch pages for somebody else."""

    HOSTS = {
        "youtube": ("youtube.com", "youtu.be", "youtube-nocookie.com"),
        "facebook": ("facebook.com", "fb.watch", "fb.com"),
    }

    @classmethod
    def platform(cls, link):
        """'youtube', 'facebook' or None."""
        try:
            parts = urlparse(link if "//" in link else "https://" + link)
            host = (parts.hostname or "").lower()
        except ValueError:
            return None
        if parts.scheme not in ("http", "https") or parts.port not in (None, 80, 443):
            return None
        for name, domains in cls.HOSTS.items():
            if any(host == d or host.endswith("." + d) for d in domains):
                return name
        return None

    @staticmethod
    def normal(link):
        return link if "//" in link else "https://" + link
