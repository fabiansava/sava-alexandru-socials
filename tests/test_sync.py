import datetime as dt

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
