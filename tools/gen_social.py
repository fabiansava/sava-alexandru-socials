#!/usr/bin/env python3
"""gen-social.py — grafica postărilor din calendarul editorial social.

Portat din sistemul acidstudios.ro și adaptat identității CivicPulse
(brand-bible §4): light-first pe fundal bone, Space Mono pentru titluri,
borduri dure fără rotunjiri, accentul verde al brandului. Semnătura vizuală:
panourile stau pe o umbră offset solidă verde — motivul brutalist al site-ului.

Citește postările din context/strategy/calendar-social.md prin parserul comun
(social_calendar), care aplică și lint-ul de conformitate: o postare care
promite ce nu există în produs sau numește partide reale NU se generează.

    python tools/gen-social.py             # toate postările
    python tools/gen-social.py --post 2    # doar postarea 2
    python tools/gen-social.py --list      # ce ar genera, fără să scrie

Ieșire: out/social/  (ignorat de git — artefacte, se regenerează)
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import CFG, ROOT  # noqa: E402
from social_calendar import (  # noqa: E402
    incarca_surse_ecou, parse_social, read_calendar, titlu_grafic,
    validate_social,
)

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Paleta personală (brand.json) — dark, cald, chihlimbar.
_P = CFG["palette_rgb"]
FUNDAL = _P["fundal"]          # #0a0a0c — dark, cald
TEXT = _P["text"]              # #f5f5f0
MUTED = _P["muted"]            # #8a8a85
ACCENT = _P["accent"]          # #e8a13c — chihlimbar
ACCENT_DEEP = _P["accent_deep"]  # #b97a1e

CACHE = os.path.expanduser(CFG["fonts"]["cache_dir"])
IESIRE = os.path.join(ROOT, "out", "social")
FORMATE = {k: tuple(v) for k, v in CFG["formats"].items()}
SABLON_DUPA_PILON = CFG["pillars"]

# Line-height pentru titluri: Space Mono e deja lat; 1.15 e strâns și lizibil.
LH = 1.15


def font(nume, marime):
    """Unește subseturile latin + latin-ext într-un TTF static (o dată)."""
    plin = os.path.join(CACHE, f"{nume}-full.ttf")
    if not os.path.exists(plin):
        from fontTools.merge import Merger
        from fontTools.ttLib import TTFont

        os.makedirs(CACHE, exist_ok=True)
        bucati = []
        for sufix in ("latin", "latin-ext"):
            t = TTFont(os.path.join(ROOT, "fonts", f"{nume}-{sufix}.woff2"))
            t.flavor = None
            cale = os.path.join(CACHE, f"{nume}-{sufix}-static.ttf")
            t.save(cale)
            bucati.append(cale)
        Merger().merge(bucati).save(plin)
    return ImageFont.truetype(plin, marime)


def grila(d, w, h, pas=60):
    """Caroiajul fin al site-ului: hairline-uri text abia vizibile pe fundal."""
    for x in range(0, w, pas):
        d.line([(x, 0), (x, h)], fill=TEXT + (7,), width=1)
    for y in range(0, h, pas):
        d.line([(0, y), (w, y)], fill=TEXT + (7,), width=1)


def rupe(text, f, latime_max, d):
    cuvinte, linii, curent = text.split(), [], ""
    for c in cuvinte:
        proba = (curent + " " + c).strip()
        if d.textlength(proba, font=f) <= latime_max:
            curent = proba
        else:
            if curent:
                linii.append(curent)
            curent = c
    if curent:
        linii.append(curent)
    return linii


def incadreaza(d, text, nume, lat_max, inalt_max, start, minim):
    """Cel mai mare corp la care titlul încape în lat_max × inalt_max."""
    size = start
    while size > minim:
        f = font(nume, size)
        linii = rupe(text, f, lat_max, d)
        prea_lat = any(d.textlength(l, font=f) > lat_max for l in linii)
        inalt = len(linii) * int(size * LH)
        if inalt <= inalt_max and not prea_lat:
            return f, linii
        size -= 3
    f = font(nume, minim)
    return f, rupe(text, f, lat_max, d)


def deseneaza_titlu(d, linii, f, x, y, culoare=TEXT):
    for linie in linii:
        d.text((x, y), linie, font=f, fill=culoare)
        y += int(f.size * LH)
    return y


def eticheta(d, x, y, text, f):
    """Chip dreptunghiular cu tracking mono — eyebrow-ul brandului."""
    spatiat = " ".join(text.upper())
    lat = d.textlength(spatiat, font=f)
    inalt = f.size + 20
    d.rectangle([x, y, x + lat + 36, y + inalt],
                fill=ACCENT + (26,), outline=ACCENT_DEEP + (150,), width=1)
    d.text((x + 18, y + inalt / 2), spatiat, font=f, fill=ACCENT, anchor="lm")
    return inalt


def wordmark(d, x, y, marime):
    """S_A cu underscore chihlimbar — semnătura personală."""
    f = font("SpaceMono-700", marime)
    cx = x
    for bucata in CFG["wordmark"]:
        culoare = ACCENT if bucata == "_" else TEXT
        d.text((cx, y), bucata, font=f, fill=culoare)
        cx += d.textlength(bucata, font=f)
    return f.size


def subsol(d, w, h, marja, baza):
    """Wordmark stânga, handle-ul dreapta. Înălțimea ocupată jos."""
    marime = max(20, int(baza * 0.030))
    y = h - marja - int(marime * 1.25)
    wordmark(d, marja, y, marime)
    f_url = font("SpaceMono-400", max(13, int(baza * 0.016)))
    d.text((w - marja, y + marime * 0.55), CFG["handle"],
           font=f_url, fill=MUTED, anchor="rm")
    return int(marime * 1.25)


def panou_captura(img, d, cale, x, y, lat, inalt, baza, ancora="centru"):
    """Captura în panou cu bordură dură + umbra offset solidă chihlimbar —
    semnătura brutalistă. Fără rotunjiri: contrastul e identitatea.

    `ancora="stanga"` taie fereastra din stânga capturii, nu din centru —
    pe panourile înalte și înguste (LinkedIn) centrul unei capturi late
    arată text ciopârțit; stânga arată sidebar-ul cu brandul aplicației."""
    if not os.path.exists(cale):
        return
    off = max(8, int(baza * 0.011))
    d.rectangle([x + off, y + off, x + lat + off, y + inalt + off], fill=ACCENT)

    foto = Image.open(cale).convert("RGB")
    r = max(lat / foto.width, inalt / foto.height)
    foto = foto.resize((round(foto.width * r), round(foto.height * r)),
                       Image.LANCZOS)
    st = 0 if ancora == "stanga" else (foto.width - lat) // 2
    foto = foto.crop((st, 0, st + lat, inalt))
    img.paste(foto, (x, y))
    d.rectangle([x, y, x + lat - 1, y + inalt - 1],
                outline=TEXT, width=max(2, int(baza * 0.0028)))


def _inalt_subsol(baza):
    return int(max(20, int(baza * 0.030)) * 1.25)


def _shot_orizontal(post, w, h, baza, cale):
    """Format lat (LinkedIn): panou stânga, etichetă + titlu dreapta."""
    img = Image.new("RGB", (w, h), FUNDAL)
    d = ImageDraw.Draw(img, "RGBA")
    grila(d, w, h, pas=int(baza * 0.075))

    marja = int(baza * 0.075)
    pan_lat = int(w * 0.46)
    pan_inalt = h - 2 * marja - max(8, int(baza * 0.011))
    panou_captura(img, d, cale, marja, marja, pan_lat, pan_inalt, baza,
                  ancora="stanga")

    col_x = marja + pan_lat + int(baza * 0.07)
    col_lat = w - col_x - marja
    f_et = font("SpaceMono-400", max(13, int(baza * 0.02)))
    inalt_jos = _inalt_subsol(baza)

    inalt_et = f_et.size + 20
    buget = h - 2 * marja - inalt_et - inalt_jos - int(baza * 0.10)
    f_tit, linii = incadreaza(d, titlu_grafic(post), "SpaceMono-700",
                              col_lat, buget, int(baza * 0.058), int(baza * 0.036))
    inalt_titlu = len(linii) * int(f_tit.size * LH)

    grup = inalt_et + int(baza * 0.045) + inalt_titlu
    y = marja + max(0, (h - 2 * marja - inalt_jos - int(baza * 0.03) - grup) // 2)
    y += eticheta(d, col_x, y, post["pillar"], f_et) + int(baza * 0.045)
    deseneaza_titlu(d, linii, f_tit, col_x, y)

    marime = max(18, int(baza * 0.030))
    wordmark(d, col_x, h - marja - int(marime * 1.25), marime)
    return img


def sablon_shot(post, w, h):
    """Captura de produs în panou pe fundal + etichetă și titlu.
    Pe formatele late și scunde (LinkedIn) trece pe orizontal."""
    baza = min(w, h)
    cale = os.path.join(ROOT, post["image"].lstrip("/"))

    if w > h * 1.2:
        return _shot_orizontal(post, w, h, baza, cale)

    img = Image.new("RGB", (w, h), FUNDAL)
    d = ImageDraw.Draw(img, "RGBA")
    grila(d, w, h, pas=int(baza * 0.075))

    marja = int(baza * 0.075)
    f_et = font("SpaceMono-400", max(13, int(baza * 0.017)))
    inalt_jos = _inalt_subsol(baza)

    pan_lat = w - 2 * marja - max(8, int(baza * 0.011))
    pan_inalt = int(baza * (0.62 if w > h else 0.42))

    inalt_et = f_et.size + 20
    buget_titlu = int(baza * 0.28)
    f_tit, linii = incadreaza(d, titlu_grafic(post), "SpaceMono-700",
                              pan_lat, buget_titlu, int(baza * 0.052), int(baza * 0.03))
    inalt_titlu = len(linii) * int(f_tit.size * LH)

    grup = (inalt_et + int(baza * 0.03) + pan_inalt + int(baza * 0.05)
            + inalt_titlu)
    sus, jos = marja, h - marja - inalt_jos - int(baza * 0.03)
    y = sus + max(0, (jos - sus - grup) // 2)

    y += eticheta(d, marja, y, post["pillar"], f_et) + int(baza * 0.03)
    panou_captura(img, d, cale, marja, y, pan_lat, pan_inalt, baza)
    y += pan_inalt + int(baza * 0.05)

    deseneaza_titlu(d, linii, f_tit, marja, y)
    subsol(d, w, h, marja, baza)
    return img


def sablon_text(post, w, h):
    """Tipografic: titlul e mesajul. Bloc centrat, bară accent sub el."""
    baza = min(w, h)
    img = Image.new("RGB", (w, h), FUNDAL)
    d = ImageDraw.Draw(img, "RGBA")
    grila(d, w, h, pas=int(baza * 0.072))

    marja = int(baza * 0.085)
    f_et = font("SpaceMono-400", max(13, int(baza * 0.017)))
    inalt_jos = _inalt_subsol(baza)

    inalt_et = f_et.size + 20
    buget = int(baza * 0.46)
    f_tit, linii = incadreaza(d, titlu_grafic(post), "SpaceMono-700",
                              w - 2 * marja, buget, int(baza * 0.072), int(baza * 0.042))
    inalt_titlu = len(linii) * int(f_tit.size * LH)

    grup = inalt_et + int(baza * 0.04) + inalt_titlu + int(baza * 0.04)
    sus, jos = marja, h - marja - inalt_jos - int(baza * 0.03)
    y = sus + max(0, (jos - sus - grup) // 2)

    y += eticheta(d, marja, y, post["pillar"], f_et) + int(baza * 0.04)
    y = deseneaza_titlu(d, linii, f_tit, marja, y, culoare=TEXT)
    d.rectangle([marja, y + int(baza * 0.02), marja + int(baza * 0.11),
                 y + int(baza * 0.02) + max(4, int(baza * 0.006))], fill=ACCENT)

    subsol(d, w, h, marja, baza)
    return img


def sablon_foto(post, w, h):
    """Fotografie full-bleed cover-crop, gradient întunecat jos, titlu peste.
    Șablonul pilonilor Personal și Parfum — fotografia E mesajul."""
    baza = min(w, h)
    img = Image.new("RGB", (w, h), FUNDAL)
    cale = os.path.join(ROOT, post["image"].lstrip("/")) if post["image"] else ""
    if cale and os.path.exists(cale):
        foto = Image.open(cale).convert("RGB")
        r = max(w / foto.width, h / foto.height)
        foto = foto.resize((round(foto.width * r), round(foto.height * r)),
                           Image.LANCZOS)
        st = (foto.width - w) // 2
        sus = (foto.height - h) // 2
        img.paste(foto.crop((st, sus, st + w, sus + h)), (0, 0))

    # gradient spre FUNDAL pe jumătatea de jos — lizibilitatea titlului
    grad = Image.new("L", (1, h), 0)
    for y in range(h):
        t = max(0.0, y / h - 0.45) / 0.55
        grad.putpixel((0, y), int(235 * t))
    img.paste(Image.new("RGB", (w, h), FUNDAL), (0, 0),
              grad.resize((w, h)))

    d = ImageDraw.Draw(img, "RGBA")
    marja = int(baza * 0.075)
    f_et = font("SpaceMono-400", max(13, int(baza * 0.017)))
    eticheta(d, marja, marja, post["pillar"], f_et)

    inalt_jos = _inalt_subsol(baza)
    f_tit, linii = incadreaza(d, titlu_grafic(post), "SpaceMono-700",
                              w - 2 * marja, int(baza * 0.30),
                              int(baza * 0.06), int(baza * 0.036))
    inalt_titlu = len(linii) * int(f_tit.size * LH)
    y = h - marja - inalt_jos - int(baza * 0.04) - inalt_titlu
    deseneaza_titlu(d, linii, f_tit, marja, y, culoare=TEXT)
    subsol(d, w, h, marja, baza)
    return img


SABLOANE = {"shot": sablon_shot, "text": sablon_text, "foto": sablon_foto}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--post", type=int, help="doar postarea cu numărul N")
    ap.add_argument("--list", action="store_true", help="arată ce ar genera")
    a = ap.parse_args()

    posts = parse_social(read_calendar())
    erori = validate_social(posts, incarca_surse_ecou())
    if erori:
        print("Calendarul nu trece validarea + lint-ul de conformitate:")
        for e in erori:
            print(f"  ✗ {e}")
        return 1

    if a.post:
        posts = [p for p in posts if p["num"] == a.post]

    os.makedirs(IESIRE, exist_ok=True)
    scrise = 0

    for p in posts:
        tip = SABLON_DUPA_PILON.get(p["pillar"], "text")
        if a.list:
            print(f"  {p['id']:6} {tip:6} {p['pillar']:10} {p['title'][:44]}")
            continue
        for nume_f, (w, h) in FORMATE.items():
            img = SABLOANE[tip](p, w, h)
            cale = os.path.join(IESIRE, f"{p['id']}-{nume_f}.png")
            img.save(cale, "PNG", optimize=True)
            scrise += 1
        print(f"  {p['id']:6} {tip:6} {p['title'][:50]}")

    if not a.list:
        print(f"\n{scrise} imagini în out/social/ "
              f"({len(posts)} postări × {len(FORMATE)} formate)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
