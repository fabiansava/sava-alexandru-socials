#!/usr/bin/env python3
"""gen_sync.py — ce postează brandurile, ce ecouri există, ce sloturi-s libere.

Citește calendarele Acid/Civic direct de pe disc (căile din brand.json →
sync_sources). Nu postează nimic: scrie out/sync-report.md, materia primă
pentru sesiunea de scris calendarul personal.

    python tools/gen_sync.py                # fereastra: azi + 14 zile
    python tools/gen_sync.py --azi 2026-08-12
"""
import argparse
import datetime as dt
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import CFG, ROOT, CALENDAR  # noqa: E402
from schedule import program  # noqa: E402
from social_calendar import parse_brand, parse_social  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

FEREASTRA = 14  # zile


def date_brand(posts, src_cfg):
    """[(post, dată|None)] — meta **Data:** are prioritate; altfel
    reconstruim cu program(start, cadence). Fără start → None."""
    start = src_cfg.get("start")
    reconstruite = (program(dt.date.fromisoformat(start), len(posts),
                            src_cfg["cadence"]["weekdays"])
                    if start else [None] * len(posts))
    return [(p, p["data"] or r) for p, r in zip(posts, reconstruite)]


def sloturi_libere(azi, zile, ocupate):
    """Datele Ma/Jo din fereastră care nu-s în ocupate.
    ocupate = set de date de exclus explicit (gol în raportul curent —
    ocuparea reală trăiește în coada Publer)."""
    libere = []
    for i in range(zile):
        d = azi + dt.timedelta(days=i)
        if d.weekday() in CFG["cadence"]["weekdays"] and d not in ocupate:
            libere.append(d)
    return libere


def raport(azi):
    linii = [f"# Sync report — {azi.isoformat()} (+{FEREASTRA} zile)", ""]

    ecouri = {}
    if os.path.exists(CALENDAR):
        personal = parse_social(io.open(CALENDAR, encoding="utf-8").read())
        ecouri = {p["ecou"]: p["id"] for p in personal if p.get("ecou")}

    for nume, src in CFG["sync_sources"].items():
        cale = os.path.normpath(os.path.join(ROOT, src["calendar"]))
        linii.append(f"## {nume} — {src['calendar']}")
        if not os.path.exists(cale):
            linii += ["", "⚠ calendarul nu e accesibil pe disc", ""]
            continue
        if not src.get("start"):
            linii.append("⚠ `start` necompletat în brand.json → datele "
                         "posturilor fără meta **Data:** sunt necunoscute")
        linii.append("")
        posts = parse_brand(io.open(cale, encoding="utf-8").read())
        for p, data in date_brand(posts, src):
            if data and not (azi <= data < azi + dt.timedelta(FEREASTRA)):
                continue
            cheie = f"{nume}:{p['id']}"
            ecou = (f"ecou: {ecouri[cheie]}" if cheie in ecouri
                    else "FĂRĂ ECOU")
            cand = data.isoformat() if data else "dată necunoscută"
            linii.append(f"- `{cheie}` {cand} · {p['pillar'] or '?'} · "
                         f"{p['title'][:60]} · {ecou}")
        linii.append("")

    linii.append("## Sloturi personale Ma/Jo în fereastră")
    linii.append("")
    linii.append("(verifică suprapunerile în coada Publer înainte de programare)")
    linii.append("")
    for d in sloturi_libere(azi, FEREASTRA, set()):
        zile_ro = ["Luni", "Marți", "Miercuri", "Joi", "Vineri",
                   "Sâmbătă", "Duminică"]
        linii.append(f"- {d.isoformat()} ({zile_ro[d.weekday()]})")
    linii.append("")
    linii.append("Unghiuri de ecou: reacția ta de fondator la postul de "
                 "brand — ce nu încape în vocea firmei (îndoieli, culise, "
                 "lecția personală). Nu repeta copy-ul.")
    return "\n".join(linii)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--azi", help="data de referință YYYY-MM-DD (implicit azi)")
    a = ap.parse_args()
    azi = dt.date.fromisoformat(a.azi) if a.azi else dt.date.today()

    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    cale = os.path.join(ROOT, "out", "sync-report.md")
    text = raport(azi)
    io.open(cale, "w", encoding="utf-8", newline="\n").write(text + "\n")
    print(text)
    print(f"\nscris: {cale}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
