# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import re


class TagCleaner:
    """Tags of a note: short lower-case words. "#Trip, trip , Food  & Wine" -> ["trip", "food & wine"]."""

    MAX_TAGS = 10
    MAX_LENGTH = 30

    @classmethod
    def clean(cls, value):
        """A comma separated text or a list of texts -> a clean list without repeats. Anything else gives an empty list."""
        if isinstance(value, str):
            value = value.split(",")
        if not isinstance(value, (list, tuple)):
            return []
        result = []
        for item in value:
            if not isinstance(item, str):
                continue
            tag = re.sub(r"\s+", " ", item.replace("#", " ")).strip().lower()[: cls.MAX_LENGTH].strip()
            if tag and tag not in result:
                result.append(tag)
        return result[: cls.MAX_TAGS]
