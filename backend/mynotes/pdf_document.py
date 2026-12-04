# Copyright (c) 2026 Aleksey Karchev. All rights reserved. See LICENSE.
import os
import re
from html.parser import HTMLParser

from fpdf import FPDF
from PIL import Image

MM_PER_POINT = 0.3528
FONT_SIZES = {"1": 8, "2": 9.5, "3": 11, "4": 13, "5": 16, "6": 20, "7": 26}      # <font size="N"> -> points
RTL_LETTER = re.compile(r"[֐-ࣿיִ-﷿ﹰ-﻿]")             # Hebrew and Arabic blocks
ANY_LETTER = re.compile(r"[^\W\d_]")


def is_rtl(text):
    """True when most letters are Hebrew / Arabic: the paragraph is then written right to left."""
    right_to_left = len(RTL_LETTER.findall(text))
    return right_to_left > 0 and right_to_left * 2 > len(ANY_LETTER.findall(text))


class CommentRuns(HTMLParser):
    """Turns the (already cleaned) comment HTML into paragraphs of runs: (text, bold, italic, underline, points)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.paragraphs = []
        self.runs = []
        self.bold = self.italic = self.underline = 0
        self.sizes = [FONT_SIZES["3"]]

    def _end_paragraph(self, even_if_empty=False):
        if self.runs or even_if_empty:
            self.paragraphs.append(self.runs)
        self.runs = []

    def handle_starttag(self, tag, attrs):
        if tag in ("b", "strong"):
            self.bold += 1
        elif tag in ("i", "em"):
            self.italic += 1
        elif tag == "u":
            self.underline += 1
        elif tag == "font":
            self.sizes.append(FONT_SIZES.get(dict(attrs).get("size", ""), self.sizes[-1]))
        elif tag in ("div", "p"):
            self._end_paragraph()
        elif tag == "br":
            self._end_paragraph(even_if_empty=True)

    def handle_endtag(self, tag):
        if tag in ("b", "strong"):
            self.bold = max(0, self.bold - 1)
        elif tag in ("i", "em"):
            self.italic = max(0, self.italic - 1)
        elif tag == "u":
            self.underline = max(0, self.underline - 1)
        elif tag == "font" and len(self.sizes) > 1:
            self.sizes.pop()
        elif tag in ("div", "p"):
            self._end_paragraph()

    def handle_data(self, data):
        text = re.sub(r"\s+", " ", data)
        if text.strip() or (self.runs and text):
            self.runs.append((text, bool(self.bold), bool(self.italic), bool(self.underline), self.sizes[-1]))

    @classmethod
    def parse(cls, html):
        parser = cls()
        parser.feed(html or "")
        parser.close()
        parser._end_paragraph()
        for runs in parser.paragraphs:                      # no spaces at the edges of a line
            if runs:
                runs[0] = (runs[0][0].lstrip(),) + runs[0][1:]
                runs[-1] = (runs[-1][0].rstrip(),) + runs[-1][1:]
        return parser.paragraphs


class _Pdf(FPDF):
    footer_text = ""

    def footer(self):
        self.set_y(-12)
        self.set_font("Dej", "", 8)
        self.set_text_color(130, 138, 150)
        self.cell(self.epw / 2, 6, self.footer_text, align="L")
        self.cell(self.epw / 2, 6, f"{self.page_no()} / {{nb}}", align="R")


class PdfDocument:
    """One PDF: folder headings and notes (title, folder path, date, link, text, pictures)."""

    MARGIN = 18
    FONT = "Dej"

    def __init__(self, font_dir, upload_dir, footer_text="MyNotesPlus"):
        self.upload_dir = upload_dir
        pdf = _Pdf(format="A4")
        pdf.set_margins(self.MARGIN, self.MARGIN, self.MARGIN)
        pdf.set_auto_page_break(True, 18)
        for style, name in (("", "DejaVuSans"), ("B", "DejaVuSans-Bold"), ("I", "DejaVuSans-Oblique"), ("BI", "DejaVuSans-BoldOblique")):
            pdf.add_font(self.FONT, style, os.path.join(font_dir, name + ".ttf"))
        try:
            pdf.set_text_shaping(True)          # needed for Hebrew (right to left)
        except Exception:                       # uharfbuzz missing: everything but Hebrew still works
            pass
        pdf.footer_text = footer_text
        pdf.alias_nb_pages()
        pdf.set_title(footer_text)
        pdf.set_creator("MyNotesPlus")
        pdf.add_page()
        self.pdf = pdf

    # ---- text helpers ----------------------------------------------------
    def _text(self, text, style="", size=11, color=(23, 32, 51), line=None, link=None):
        pdf = self.pdf
        pdf.set_font(self.FONT, style, size)
        pdf.set_text_color(*color)
        pdf.multi_cell(0, line or size * MM_PER_POINT * 1.4, text, align="R" if is_rtl(text) else "L",
                       new_x="LMARGIN", new_y="NEXT", link=link or "")

    def heading(self, text, level=1):
        """A folder heading (also a bookmark in the PDF)."""
        pdf = self.pdf
        if pdf.get_y() > pdf.h - 55:
            pdf.add_page()
        pdf.start_section(text, level=level - 1)
        pdf.ln(2)
        self._text(text, "B", {1: 20, 2: 17, 3: 14}.get(level, 14), line={1: 9, 2: 8, 3: 7}.get(level, 7))
        pdf.set_draw_color(220, 226, 234)
        pdf.line(self.MARGIN, pdf.get_y() + 1, pdf.w - self.MARGIN, pdf.get_y() + 1)
        pdf.ln(5)

    def note(self, note, path, with_pictures=True, bookmark_level=2):
        pdf = self.pdf
        if pdf.get_y() > pdf.h - 60:
            pdf.add_page()
        pdf.start_section(note["title"][:100], level=bookmark_level - 1)
        self._text(note["title"], "B", 15, line=7.2)
        meta = path + ("   ·   " + note["created"][:10] if note.get("created") else "")
        self._text(meta, "", 8.5, color=(102, 112, 133), line=5)
        if note.get("link"):
            shown = re.sub(r"^https?://", "", note["link"])
            self._text(shown if len(shown) < 100 else shown[:99] + "…", "", 9.5, color=(20, 80, 190), line=5.5, link=note["link"])
        pdf.ln(2)
        self._comment(note.get("comment", ""))
        if with_pictures:
            for picture in note.get("pictures", []):
                self._picture(picture["url"])
        pdf.ln(3)
        pdf.set_draw_color(225, 229, 236)
        pdf.line(self.MARGIN, pdf.get_y(), pdf.w - self.MARGIN, pdf.get_y())
        pdf.ln(6)

    def _comment(self, html):
        pdf = self.pdf
        for runs in CommentRuns.parse(html):
            biggest = max((run[4] for run in runs), default=11)
            line = biggest * MM_PER_POINT * 1.45
            if not runs:                                                    # an empty line the user typed
                pdf.ln(line)
                continue
            plain = "".join(run[0] for run in runs)
            if is_rtl(plain):                                               # right to left: one block, first run's style
                _, bold, italic, underline, size = runs[0]
                style = ("B" if bold else "") + ("I" if italic else "") + ("U" if underline else "")
                self._text(plain, style, biggest, line=line)
                continue
            pdf.set_text_color(23, 32, 51)
            for text, bold, italic, underline, size in runs:
                pdf.set_font(self.FONT, ("B" if bold else "") + ("I" if italic else "") + ("U" if underline else ""), size)
                pdf.write(line, text)
            pdf.ln(line)

    def _picture(self, url):
        pdf = self.pdf
        path = os.path.join(self.upload_dir, os.path.basename(url))
        try:
            with Image.open(path) as image:
                width, height = image.size
            max_w, max_h = min(pdf.epw, 150), 110
            scale = min(max_w / width, max_h / height, 0.35)                # 0.35 mm per pixel: never blow a small picture up
            w_mm, h_mm = width * scale, height * scale
            if pdf.get_y() + h_mm > pdf.h - 20:
                pdf.add_page()
            pdf.image(path, x=self.MARGIN, w=w_mm, h=h_mm)
            pdf.ln(3)
        except Exception:
            self._text("[picture could not be read]", "I", 9, color=(150, 156, 168), line=5)

    def output(self):
        return bytes(self.pdf.output())
