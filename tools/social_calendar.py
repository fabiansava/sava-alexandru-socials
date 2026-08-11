#!/usr/bin/env python3
"""social_calendar.py — parserul calendarului editorial social (personal +
brand-uri Acid/Civic).

Portat din civicpulse.ro/tools/social_calendar.py. Diferă de sursă:

1. **Format personal.** Meta-linia nu mai poartă `**Demo:**` (nu există cont
   demo aici) — poartă în schimb `**Ecou:**`, referința opțională către o
   postare dintr-un calendar brand pe care personalul o „ecouă".
2. **Parser tolerant pentru calendarele brand.** `parse_brand` citește doar
   ce-i trebuie sync-ului (id, titlu, pilon, dată, texte) din calendarele
   Acid/Civic, fără să impună formatul strict al meta-liniei personale.

Lint-ul de conformitate (`INTERZISE` etc.) nu e portat aici — revine în
Task 4.
"""
import io
import re

from config import CFG, ROOT, CALENDAR


def read_calendar():
    return io.open(CALENDAR, encoding="utf-8").read()


WEEK_RE = re.compile(r"^# SĂPTĂMÂNA (\d+)", re.M)
POST_RE = re.compile(r"^## .*?Post (\d+) [—-] (.+)$", re.M)
# `**Imagine:**` acceptă și „—" (postări pur tipografice, fără captură).
# `**Ecou:**` e opțional — trimite către o postare dintr-un calendar brand
# (ex. „civic:w1p1") pe care postarea personală o reia/comentează.
META_RE = re.compile(
    r"^\*\*Imagine:\*\*\s*(?:`([^`]+)`|—)\s*·\s*\*\*Pilon:\*\*\s*([^·\n]+?)"
    r"(?:\s*·\s*\*\*Ecou:\*\*\s*([a-z]+:w\d+p\d+))?\s*$",
    re.M,
)
# Calendarele brand (acid/civic): meta-linii diferite între ele; extragem
# tolerant, câmp cu câmp, nu cu un singur regex de linie.
BRAND_PILON_RE = re.compile(r"\*\*Pilon:\*\*\s*([^·\n]+)")
BRAND_DATA_RE = re.compile(r"\*\*Data:\*\*\s*(\d{4}-\d{2}-\d{2})")
PLATFORM_RE = re.compile(
    r"^\*\*(LinkedIn|Facebook|Instagram)\*\*\s*\n```\n(.*?)\n```", re.M | re.S
)

PLATFORMS = ("facebook", "instagram")
PILONI = set(CFG["pillars"])


def parse_social(md):
    week_offsets = [(m.start(), int(m.group(1))) for m in WEEK_RE.finditer(md)]
    heads = list(POST_RE.finditer(md))
    posts = []

    for i, head in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(md)
        body = md[head.start():end]
        meta = META_RE.search(body)
        earlier = [w for off, w in week_offsets if off < head.start()]
        week = earlier[-1] if earlier else None
        num = int(head.group(1))

        image = meta.group(1) if meta and meta.group(1) else None
        if image:
            image = image.strip().replace("\\", "/")

        posts.append({
            "id": f"w{week}p{num}",
            "num": num,
            "week": week,
            "title": head.group(2).strip(),
            "image": image,
            "pillar": meta.group(2).strip() if meta else None,
            "ecou": meta.group(3) if meta else None,
            "texts": {
                name.lower(): text.strip()
                for name, text in PLATFORM_RE.findall(body)
            },
        })

    return posts


def parse_brand(md):
    """Parser tolerant pentru calendarele Acid/Civic — doar ce-i trebuie
    sync-ului: id, titlu, pilon, dată planificată (dacă există), texte."""
    import datetime as dt
    week_offsets = [(m.start(), int(m.group(1))) for m in WEEK_RE.finditer(md)]
    heads = list(POST_RE.finditer(md))
    posts = []
    for i, head in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(md)
        body = md[head.start():end]
        earlier = [w for off, w in week_offsets if off < head.start()]
        week = earlier[-1] if earlier else None
        pilon = BRAND_PILON_RE.search(body)
        data = BRAND_DATA_RE.search(body)
        posts.append({
            "id": f"w{week}p{int(head.group(1))}",
            "num": int(head.group(1)),
            "week": week,
            "title": head.group(2).strip(),
            "pillar": pilon.group(1).strip() if pilon else None,
            "data": dt.date.fromisoformat(data.group(1)) if data else None,
            "texts": {n.lower(): t.strip()
                      for n, t in PLATFORM_RE.findall(body)},
        })
    return posts


def titlu_grafic(post):
    """Titlul de pe imagine = prima frază din copy-ul de Facebook.

    Titlurile din calendar („Educativ: revista presei") sunt etichete
    editoriale, nu titluri publice. Prima frază din copy e deja scrisă
    ca hook, în registrul potrivit.
    """
    text = post["texts"].get("facebook") or post["title"]
    text = text.strip().split("\n")[0]

    # fonturile brandului n-au emoji; ar ieși pătrățele
    text = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️]", "", text).strip()

    m = re.search(r"^(.{20,110}?[.!?])(\s|$)", text)
    if m:
        text = m.group(1)
    elif len(text) > 110:
        text = text[:107].rsplit(" ", 1)[0] + "…"

    return text.strip()
