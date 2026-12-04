# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import re


class LinkCleaner:
    """A note link must be a web address. 'example.com' becomes 'https://example.com'."""

    WEB = re.compile(r"^https?://\S+$", re.IGNORECASE)
    # something like "javascript:", "data:", "mailto:" (but not "example.com:8080")
    OTHER_SCHEME = re.compile(r"^[a-z][a-z0-9+.\-]*:(?!\d)", re.IGNORECASE)

    @classmethod
    def clean(cls, link):
        """Return the cleaned link, '' for no link, or None when it is not allowed."""
        link = (link or "").strip()
        if not link:
            return ""
        if cls.WEB.match(link):
            return link
        if cls.OTHER_SCHEME.match(link) or re.search(r"\s", link):
            return None
        return "https://" + link
