"""Invented parish papers: typed PDF, photographed page, Word file, web page. Nothing here is a real parish."""
from __future__ import annotations

import io
from datetime import date, timedelta

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


def day(d: date) -> str:
    n = d.day
    end = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{end} {d:%B %Y}"


def lines(parish: str, sunday: date, tag: str, also: date | None = None) -> list[str]:
    """One newsletter. *tag* is a made-up word that says which paper this is."""
    head = [f"{parish.upper()} PARISH NEWSLETTER", f"Sunday {day(sunday)}" + (f" and Sunday {day(also)}" if also else ""),
            f"Parish office open weekday mornings. Reference {tag} {tag}."]
    body = [f"Saturday {day(sunday - timedelta(1))}: Vigil Mass 6.30pm for Mary Byrne (anniversary).",
            f"Sunday {day(sunday)}: Mass 11.00am for the people of the parish."]
    for n in range(1, 7):
        d = sunday + timedelta(n)
        body.append(f"{d:%A} {day(d)}: Mass 10.00am in {parish} church, intentions of the family.")
    if also:
        body.append(f"Sunday {day(also)}: Mass 11.00am. This newsletter covers two weeks over Christmas.")
    tail = ["Confessions: Saturday 6.00pm. Eucharistic Adoration on Friday after Mass.",
            "Anniversaries: John Kelly, Ann Doyle. Please pray for the sick of our parish.",
            "Readers and ministers of the Eucharist: the new rota is in the sacristy.",
            "Saint Vincent de Paul: hampers can be left at the back gate before Wednesday.",
            "The choir practises upstairs each Thursday evening and new singers are welcome.",
            "Cemetery committee meeting: volunteers needed to trim hedges and paint railings.",
            "Youth club outing to the swimming pool, permission slips from leaders please.",
            "Defibrillator training takes place in the community centre, bring comfortable clothes.",
            "Lost property: a child's blue glove and a pair of reading glasses were found.",
            "Collection last week: 640 euro. Thank you for your generosity. Baptisms are on the first Sunday."]
    return head + body + tail


def _masthead() -> Image.Image:
    """A grainy picture across the foot, so that the file weighs what a real newsletter does (the harvest throws out PDFs under 20 KB)."""
    return Image.effect_noise((500, 80), 40).convert("L")


def pdf(text: list[str]) -> bytes:
    out = io.BytesIO()
    c = canvas.Canvas(out, pagesize=A4, invariant=1)
    y = 800
    for i, line in enumerate(text):
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 16 if i == 0 else 11)
        c.drawString(50, y, line)
        y -= 24
    c.drawImage(ImageReader(_masthead()), 50, 30, width=500, height=60)
    c.save()
    return out.getvalue()


def picture(text: list[str], kind: str = "JPEG") -> bytes:
    """A scanned or photographed page: words that are only pixels."""
    im = Image.new("RGB", (1240, 1754), "white")
    d = ImageDraw.Draw(im)
    def font(size):
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
    y = 70
    for i, line in enumerate(text):
        size = 40 if i == 0 else 25
        while d.textlength(line, font=font(size)) > 1140:
            size -= 1
        d.text((50, y), line, fill="black", font=font(size))
        y += 80
    out = io.BytesIO()
    im.rotate(0.4, fillcolor="white").save(out, kind, quality=85) if kind == "JPEG" else im.save(out, kind)
    return out.getvalue()


def docx(text: list[str]) -> bytes:
    from docx import Document
    from docx.shared import Inches

    doc = Document()
    for line in text:
        doc.add_paragraph(line)
    foot = io.BytesIO()
    _masthead().save(foot, "PNG")
    doc.add_picture(foot, width=Inches(6))
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def page(body: str, title: str = "Parish website") -> str:
    return f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title></head><body>{body}</body></html>"


def typed(text: list[str]) -> str:
    return "<article class='entry-content'><h1>%s</h1>%s</article>" % (text[0], "".join(f"<p>{line}</p>" for line in text[1:]))
