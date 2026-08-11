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
3. **Lint de conformitate.** `INTERZISE` + regulile anti-spam (hashtag,
   emoji, dedup) și regulile de Ecou (meta/format/sursă/repost) — portate
   din civicpulse (produs-realitate §NU) și extinse pentru personalul FB+IG.
"""
import io
import os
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


# ---------------------------------------------------------------------------
# Lint. Regulile de conformitate sunt portate din civicpulse (produs-realitate
# §NU) — postările personale vorbesc despre CivicPulse, deci aceleași claim-uri
# interzise se aplică. Partidele: case-SENSITIVE intenționat („aur", „pot").
_I = re.IGNORECASE
INTERZISE = [
    ("rapoarte PDF nu există în produsul CivicPulse",
     re.compile(r"\bpdf\b", _I)),
    ("alerte pe email/SMS nu există în CivicPulse",
     re.compile(r"(alert|notific|raport|digest|trimit)\w*[^.\n]{0,40}?"
                r"\b(e-?mail|sms)\b", _I)),
    ("digest pe email nu există",
     re.compile(r"\bdigest\b", _I)),
    ("social listening nu există",
     re.compile(r"\bsocial\s*listening\b", _I)),
    ("partide reale nu se numesc în materiale publice",
     re.compile(r"\b(PSD|PNL|USR|AUR|UDMR|UNPR|POT|SOS)\b")),
    ("prețurile nu se publică",
     re.compile(r"\d[\d.,]*\s*(lei|ron|eur|euro|€)\b", _I)),
    ("limbaj de abur",
     re.compile(r"revoluționar|de ultimă generație|🚀", _I)),
]

HASHTAG_RE = re.compile(r"#\w+")
EMOJI_RE = re.compile(r"[\U0001F000-\U0001FAFF☀-➿]")
ECOU_RE = re.compile(r"^(acid|civic):w\d+p\d+$")
MAX_HASHTAG_IG = 5
MAX_EMOJI = 2


def lint_text(text):
    """Lista abaterilor de conformitate. Goală = curat."""
    abateri = []
    for eticheta, regex in INTERZISE:
        m = regex.search(text)
        if m:
            abateri.append(f"{eticheta}: «{m.group(0)}»")
    return abateri


def lint_post(post):
    abateri = []
    for camp in [post["title"]] + list(post["texts"].values()):
        abateri += lint_text(camp)
    fb = post["texts"].get("facebook", "")
    ig = post["texts"].get("instagram", "")
    if HASHTAG_RE.search(fb):
        abateri.append("hashtag pe Facebook (regula: zero)")
    if len(HASHTAG_RE.findall(ig)) > MAX_HASHTAG_IG:
        abateri.append(f"peste {MAX_HASHTAG_IG} hashtag-uri pe Instagram")
    for nume, text in post["texts"].items():
        if len(EMOJI_RE.findall(text)) > MAX_EMOJI:
            abateri.append(f"peste {MAX_EMOJI} emoji în copy-ul de {nume}")
    return abateri


def _propozitii(text):
    """Propozițiile normalizate (≥25 caractere) — baza dedup-ului."""
    fara_tag = HASHTAG_RE.sub("", text)
    brute = re.split(r"[.!?…]+", fara_tag)
    norme = (re.sub(r"\W+", " ", p).strip().lower() for p in brute)
    return {n for n in norme if len(n) >= 25}


def incarca_surse_ecou():
    """Textele posturilor de brand, indexate `sursa:id`. Calendarele lipsă
    de pe disc sunt sărite — validate_social le raportează ca sursă lipsă."""
    surse = {}
    for nume, src in CFG["sync_sources"].items():
        cale = os.path.normpath(os.path.join(ROOT, src["calendar"]))
        if not os.path.exists(cale):
            continue
        for p in parse_brand(io.open(cale, encoding="utf-8").read()):
            surse[f"{nume}:{p['id']}"] = list(p["texts"].values())
    return surse


def validate_social(posts, surse_ecou=None):
    """Structură + conformitate + anti-spam. Listă de erori; goală = OK."""
    erori = []
    if not posts:
        return ["calendarul nu conține nicio postare parsabilă"]

    vazute, fraze_vazute = set(), {}
    for p in posts:
        eticheta = f"Post {p['num']} (săpt. {p['week']})"
        if p["id"] in vazute:
            erori.append(f"{eticheta}: id duplicat {p['id']}")
        vazute.add(p["id"])
        if p["week"] is None:
            erori.append(f"{eticheta}: nu e sub un heading «# SĂPTĂMÂNA N»")
        if p["pillar"] not in PILONI:
            erori.append(f"{eticheta}: pilon necunoscut «{p['pillar']}» "
                         f"(valide: {', '.join(sorted(PILONI))})")
        for plat in PLATFORMS:
            if not p["texts"].get(plat):
                erori.append(f"{eticheta}: lipsește textul pentru {plat}")
        if p["pillar"] in CFG["pillars_need_image"] and not p["image"]:
            erori.append(f"{eticheta}: pilonul {p['pillar']} cere o imagine")
        if p["image"] and not os.path.exists(os.path.join(ROOT, p["image"])):
            erori.append(f"{eticheta}: imaginea nu există: {p['image']}")

        # Ecou: meta obligatorie, format valid, sursă existentă, nu repost.
        if p["pillar"] == "Ecou":
            if not p["ecou"]:
                erori.append(f"{eticheta}: pilonul Ecou cere meta **Ecou:**")
            elif not ECOU_RE.match(p["ecou"]):
                erori.append(f"{eticheta}: format Ecou invalid «{p['ecou']}»")
            elif surse_ecou is not None:
                if p["ecou"] not in surse_ecou:
                    erori.append(f"{eticheta}: sursa ecou «{p['ecou']}» nu "
                                 "există în calendarul brandului")
                else:
                    ale_sursei = set()
                    for t in surse_ecou[p["ecou"]]:
                        ale_sursei |= _propozitii(t)
                    ale_mele = set()
                    for t in p["texts"].values():
                        ale_mele |= _propozitii(t)
                    if ale_mele & ale_sursei:
                        erori.append(f"{eticheta}: repost — propoziție "
                                     "identică cu postul de brand sursă")

        # dedup între posturile personale
        for fraza in {f for t in p["texts"].values() for f in _propozitii(t)}:
            if fraza in fraze_vazute:
                erori.append(f"{eticheta}: propoziție duplicată cu "
                             f"{fraze_vazute[fraza]}")
            else:
                fraze_vazute[fraza] = p["id"]

        for abatere in lint_post(p):
            erori.append(f"{eticheta}: {abatere}")
    return erori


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
