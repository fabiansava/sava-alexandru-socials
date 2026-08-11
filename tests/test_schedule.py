import datetime as dt
from schedule import program


def test_prima_pe_start_apoi_ma_jo():
    # 2026-08-12 e miercuri; următoarele Ma/Jo: 13 (joi), 18 (marți)
    date = program(dt.date(2026, 8, 12), 3, [1, 3])
    assert date == [dt.date(2026, 8, 12), dt.date(2026, 8, 13),
                    dt.date(2026, 8, 18)]


def test_cadenta_lu_mi_vi_a_brandurilor():
    date = program(dt.date(2026, 8, 17), 3, [0, 2, 4])  # luni
    assert date == [dt.date(2026, 8, 17), dt.date(2026, 8, 19),
                    dt.date(2026, 8, 21)]
