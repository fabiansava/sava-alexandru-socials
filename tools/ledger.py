#!/usr/bin/env python3
"""ledger.py — starea publicării. Închide gap-ul --skip N din acid/civic:
re-rularea gen_publer nu mai poate re-emite postări deja exportate."""
import json
import os

from config import ROOT

PATH = os.path.join(ROOT, "state", "posted.json")


def load():
    if not os.path.exists(PATH):
        return {}
    with open(PATH, encoding="utf-8") as f:
        return json.load(f)


def save(data):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def e_emis(led, pid):
    """True dacă postul a fost deja exportat sau publicat."""
    intrare = led.get(pid, {})
    return bool(intrare.get("exported") or intrare.get("published"))


def marcheaza_export(led, pids, azi_iso):
    for pid in pids:
        led.setdefault(pid, {})["exported"] = azi_iso


def marcheaza_publicat(led, pid, platforme, data_iso):
    pub = led.setdefault(pid, {}).setdefault("published", {})
    for pl in platforme:
        pub[pl] = data_iso
