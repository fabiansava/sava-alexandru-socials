#!/usr/bin/env python3
"""config.py — încarcă brand.json, sursa unică de adevăr a brandului personal.

Închide defectul moștenit din acid/civic: token-urile de brand erau
triplicate în CSS + două scripturi, sincronizate printr-un comentariu.
Aici orice generator citește EXCLUSIV din brand.json.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALENDAR = os.path.join(ROOT, "calendar", "calendar-social.md")


def _hex_rgb(culoare):
    c = culoare.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _load():
    with open(os.path.join(ROOT, "brand.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["palette_rgb"] = {k: _hex_rgb(v) for k, v in cfg["palette"].items()}
    return cfg


CFG = _load()
