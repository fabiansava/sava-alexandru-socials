import datetime as dt
import io
import os
import tempfile

import gen_sync

BRAND = [
    {"id": "w1p1", "num": 1, "week": 1, "title": "A", "pillar": "Om",
     "data": dt.date(2026, 8, 17), "texts": {}},
    {"id": "w1p2", "num": 2, "week": 1, "title": "B", "pillar": "Proiect",
     "data": None, "texts": {}},
    {"id": "w1p3", "num": 3, "week": 1, "title": "C", "pillar": "Educativ",
     "data": None, "texts": {}},
]


def test_data_explicita_prioritara_apoi_cadenta():
    src = {"cadence": {"weekdays": [0, 2, 4]}, "start": "2026-08-17"}
    perechi = gen_sync.date_brand(BRAND, src)
    # start luni 17; reconstruit: 17, 19, 21 — dar p1 are Data explicită 17
    assert perechi[0][1] == dt.date(2026, 8, 17)
    assert perechi[1][1] == dt.date(2026, 8, 19)
    assert perechi[2][1] == dt.date(2026, 8, 21)


def test_fara_start_fara_date():
    src = {"cadence": {"weekdays": [0, 2, 4]}, "start": None}
    perechi = gen_sync.date_brand(BRAND, src)
    assert perechi[0][1] == dt.date(2026, 8, 17)  # Data explicită rămâne
    assert perechi[1][1] is None


def test_sloturi_libere_ma_jo():
    libere = gen_sync.sloturi_libere(dt.date(2026, 8, 12), 14, ocupate=set())
    assert dt.date(2026, 8, 13) in libere   # joi
    assert dt.date(2026, 8, 18) in libere   # marți
    assert dt.date(2026, 8, 17) not in libere  # luni


def test_fereastra_boundary_14_days_exclusive(tmp_path, monkeypatch):
    """Regression: post at azi+13 appears in report; post at azi+14 does NOT
    (14-day window is [azi, azi+14), exclusive of azi+14)."""
    azi = dt.date(2026, 8, 12)
    azi_plus_13 = azi + dt.timedelta(days=13)
    azi_plus_14 = azi + dt.timedelta(days=14)

    # Create temp calendar file with two posts at boundary dates
    cal_content = f"""# Test Calendar

# SĂPTĂMÂNA 1

## 📌 Post 1 — Title at azi+13
**Imagine:** — · **Data:** {azi_plus_13.isoformat()} · **Pilon:** Om

**LinkedIn**
```
Content for post at azi+13.
```

## 📌 Post 2 — Title at azi+14
**Imagine:** — · **Data:** {azi_plus_14.isoformat()} · **Pilon:** Proiect

**LinkedIn**
```
Content for post at azi+14.
```
"""
    cal_file = tmp_path / "calendar.md"
    cal_file.write_text(cal_content, encoding="utf-8")

    # Monkeypatch ROOT, CALENDAR and CFG to use temp calendar
    monkeypatch.setattr("gen_sync.ROOT", str(tmp_path))
    monkeypatch.setattr("gen_sync.CALENDAR", str(tmp_path / "personal.md"))
    monkeypatch.setattr("gen_sync.CFG", {
        "sync_sources": {
            "testbrand": {
                "calendar": "calendar.md",
                "start": None,
                "cadence": {"weekdays": [0, 2, 4]}
            }
        },
        "cadence": {"weekdays": [1, 3]}
    })

    report = gen_sync.raport(azi)

    # Post at azi+13 MUST appear
    assert "w1p1" in report.lower()
    assert azi_plus_13.isoformat() in report

    # Post at azi+14 MUST NOT appear
    assert "w1p2" not in report.lower()
    assert azi_plus_14.isoformat() not in report
