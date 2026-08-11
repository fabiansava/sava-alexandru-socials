#!/usr/bin/env python3
"""gen_publer.py — programează un lot de postări cu un singur import în Publer.

Sistem social personal (Sava Alexandru): produce DOUĂ CSV-uri Publer —
Instagram (auto-publish) și Facebook (cu Reminder Column, deci postare
manuală asistată pe profil, nu auto-publish) — plus versiunile JPG
optimizate ale graficii, găzduite pe GitHub Pages (Publer cere URL-uri
publice — nu poate citi fișiere locale).

Fluxul complet:
    python tools/gen_social.py                       # 1. grafica
    python tools/gen_publer.py --start 2026-08-12    # 2. JPG-uri + CSV-uri
    git push          # 3. GitHub Pages publică imaginile (poate dura ~1 min)
    # 4. în Publer: Bulk → publer-instagram.csv în contul IG,
    #    publer-facebook.csv în profilul FB
    python tools/mark_posted.py <id-uri>              # 5. după publicare

`--start` poate fi orice zi; prima postare cade CHIAR pe ea, restul pe
cadența din brand.json (implicit Ma/Jo). `state/posted.json` (ledger)
ține minte ce s-a emis deja, ca o rerulare să nu re-emită aceleași
postări — `--force` suprascrie protecția asta când chiar vrei re-emitere.

ATENȚIE la header-ele CSV (constanta HEADERS): sunt cele 12 coloane ale
template-ului Publer, dar Publer și-a schimbat template-ul în timp. Dacă
importul reclamă coloane, descarcă template-ul curent din ecranul de Bulk
al Publer și potrivește HEADERS cu el — o singură editare aici.
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import CFG, ROOT  # noqa: E402
from schedule import program as _program  # noqa: E402
import ledger  # noqa: E402
from social_calendar import (  # noqa: E402
    incarca_surse_ecou, parse_social, read_calendar, validate_social,
)

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Cele 12 coloane ale template-ului Publer, în ordine. Nu scoate niciuna —
# Publer cere toate 12 prezente, chiar goale. Sursa: publer.com/help
# („what-csv-template-should-i-use").
HEADERS = [
    "Date", "Text", "Link", "Media URL", "Title", "Label",
    "Alt text(s)", "Comment(s)", "Pin board, FB album, or Google category",
    "Post subtype", "CTA", "Reminder Column",
]

BAZA_URL = CFG["base_url"]
IMG_DIR = os.path.join(ROOT, "images", "social")
OUT_DIR = os.path.join(ROOT, "out", "social")
ORA = CFG["cadence"]["time"]
ZILE = CFG["cadence"]["weekdays"]
PLATFORME = {nume: p["format"] for nume, p in CFG["platforms"].items()}
DOMENII_RE = re.compile(
    r"(" + "|".join(d.replace(".", r"\.") for d in CFG["link_domains"]) + r")"
    r"(/[a-zA-Z0-9\-/\.]*)")


def link_din_text(post, platform):
    """Cea mai adâncă adresă acidstudios.ro / civicpulseai.ro menționată
    în oricare copy; None dacă postul n-are link — nu forțăm unul."""
    gasit = None
    for t in post["texts"].values():
        for m in DOMENII_RE.finditer(t):
            cand = m.group(1) + m.group(2)
            if gasit is None or len(cand) > len(gasit):
                gasit = cand
    if not gasit:
        return None
    return (f"https://{gasit}?utm_source={platform}"
            f"&utm_medium=social&utm_campaign=personal")


def alt_text(post):
    t = re.sub(r"\s+", " ", post["title"]).strip()
    return f"{CFG['alt_prefix']}{post['pillar']}: {t}"


def exporta_jpg(posts):
    """out/social/*.png -> images/social/*.jpg (optimizat, găzduit pe site)."""
    os.makedirs(IMG_DIR, exist_ok=True)
    n = 0
    for p in posts:
        for platform, fmt in PLATFORME.items():
            src = os.path.join(OUT_DIR, f"{p['id']}-{fmt}.png")
            if not os.path.exists(src):
                print(f"  LIPSĂ {src} — rulează întâi tools/gen_social.py")
                continue
            dst = os.path.join(IMG_DIR, f"{p['id']}-{platform}.jpg")
            Image.open(src).convert("RGB").save(
                dst, "JPEG", quality=86, optimize=True, progressive=True)
            n += 1
    print(f"  {n} imagini JPG în images/social/ (se publică prin git push)")


def scrie_csv(platform, posts, date_list):
    cale = os.path.join(OUT_DIR, f"publer-{platform}.csv")
    with open(cale, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADERS)
        for p, data in zip(posts, date_list):
            media = f"{BAZA_URL}/{p['id']}-{platform}.jpg"
            text = p["texts"][platform].strip()
            plat_cfg = CFG["platforms"][platform]
            link = link_din_text(p, platform)
            comentariu = (f"Detalii: {link}"
                          if plat_cfg["link_in_comment"] and link else "")
            rand = {
                "Date": f"{data:%Y/%m/%d} {ORA}",
                "Text": text,
                "Link": "",
                "Media URL": media,
                "Title": "",
                "Label": CFG["label"],
                "Alt text(s)": alt_text(p),
                "Comment(s)": comentariu,
                "Pin board, FB album, or Google category": "",
                "Post subtype": "",
                "CTA": "",
                "Reminder Column": plat_cfg["reminder_value"],
            }
            w.writerow([rand[h] for h in HEADERS])
    print(f"  publer-{platform}.csv  ({len(posts)} postări)")
    return cale


def filtreaza_emise(posts, led, force):
    """Fără postările deja emise (ledger). --force le lasă pe toate."""
    if force:
        return posts
    sarite = [p["id"] for p in posts if ledger.e_emis(led, p["id"])]
    if sarite:
        print(f"  sar {len(sarite)} postări din ledger: {', '.join(sarite)}"
              " (folosește --force ca să le re-emiți)")
    return [p for p in posts if not ledger.e_emis(led, p["id"])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", help="prima zi, format YYYY-MM-DD (implicit azi)")
    ap.add_argument("--dates",
                    help="date explicite, separate prin virgulă (YYYY-MM-DD). "
                         "Suprascrie cadența — util la tranziții.")
    ap.add_argument("--no-images", action="store_true",
                    help="doar CSV-urile, sar peste exportul JPG")
    ap.add_argument("--force", action="store_true",
                    help="include și postările deja emise din ledger")
    a = ap.parse_args()

    posts = parse_social(read_calendar())
    erori = validate_social(posts, incarca_surse_ecou())
    if erori:
        print("Calendarul nu trece validarea + lint-ul de conformitate:")
        for e in erori:
            print(f"  ✗ {e}")
        return 1

    led = ledger.load()
    posts = filtreaza_emise(posts, led, a.force)
    if not posts:
        print("  nimic de emis — totul e în ledger")
        return 0

    if a.dates:
        date_list = [dt.date.fromisoformat(x.strip()) for x in a.dates.split(",")]
        if len(date_list) < len(posts):
            print(f"  ! {len(date_list)} date pentru {len(posts)} postări — "
                  "restul cad conform cadenței după ultima dată")
            date_list += _program(date_list[-1] + dt.timedelta(days=1),
                                  len(posts) - len(date_list), ZILE)
    else:
        start = dt.date.fromisoformat(a.start) if a.start else dt.date.today()
        date_list = _program(start, len(posts), ZILE)

    zile = ["Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică"]
    print("  program:")
    for p, dd in zip(posts, date_list):
        print(f"    {dd:%d-%m} {zile[dd.weekday()]:9} {p['title'][:44]}")

    os.makedirs(OUT_DIR, exist_ok=True)
    if not a.no_images:
        exporta_jpg(posts)
    for platform in PLATFORME:
        scrie_csv(platform, posts, date_list)

    ledger.marcheaza_export(led, [p["id"] for p in posts],
                            dt.date.today().isoformat())
    ledger.save(led)

    print("\nUrmătorii pași:")
    print("  1. git push (GitHub Pages publică imaginile — pot dura ~1 min)")
    print("  2. Publer → Bulk → publer-instagram.csv în contul IG,")
    print("     publer-facebook.csv în profilul FB (posturi-reminder)")
    print("  3. după publicare: python tools/mark_posted.py <id-uri>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
