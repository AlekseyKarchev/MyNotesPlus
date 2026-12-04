# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import html
from html.parser import HTMLParser


class CommentCleaner(HTMLParser):
    """Keeps simple formatting (bold, italic, underline, size), drops the rest."""

    ALLOWED = {"b", "i", "u", "strong", "em", "br", "div", "p", "span", "font"}
    SIZES = list("1234567")

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag not in self.ALLOWED:
            return
        if tag == "font":
            size = dict(attrs).get("size", "")
            self.parts.append(f'<font size="{size}">' if size in self.SIZES else "<font>")
        else:
            self.parts.append(f"<{tag}>")

    def handle_endtag(self, tag):
        if tag in self.ALLOWED and tag != "br":
            self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        self.parts.append(html.escape(data))

    @classmethod
    def clean(cls, text):
        cleaner = cls()
        cleaner.feed(text or "")
        cleaner.close()
        return "".join(cleaner.parts)
