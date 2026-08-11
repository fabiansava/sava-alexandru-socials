#!/usr/bin/env python3
"""schedule.py — datele de postare. Partajat de gen_publer și gen_sync."""
import datetime as dt


def program(start, n, weekdays):
    """n date ancorate pe `start`: prima CHIAR pe `start` (orice zi),
    apoi cade pe zilele din `weekdays` (0=Luni). Așa poți începe azi."""
    date = [start]
    d = start
    while len(date) < n:
        d += dt.timedelta(days=1)
        if d.weekday() in weekdays:
            date.append(d)
    return date
