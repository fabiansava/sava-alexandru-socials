#!/usr/bin/env python3
"""mark_posted.py — marchează postări ca publicate în state/posted.json.

    python tools/mark_posted.py w1p1 w1p2              # ambele platforme
    python tools/mark_posted.py w1p1 --platform facebook
"""
import argparse
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+", help="id-uri de post, ex. w1p1")
    ap.add_argument("--platform", default="all",
                    choices=["facebook", "instagram", "all"])
    a = ap.parse_args()

    platforme = (["facebook", "instagram"] if a.platform == "all"
                 else [a.platform])
    led = ledger.load()
    azi = dt.date.today().isoformat()
    for pid in a.ids:
        ledger.marcheaza_publicat(led, pid, platforme, azi)
        print(f"  {pid}: publicat pe {', '.join(platforme)} ({azi})")
    ledger.save(led)
    return 0


if __name__ == "__main__":
    sys.exit(main())
