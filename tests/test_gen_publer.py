import csv
import datetime as dt
import os

import gen_publer
import ledger


def _post(pid="w1p1"):
    return {"id": pid, "num": 1, "week": 1, "title": "Titlu editorial",
            "image": None, "pillar": "Educativ", "ecou": None,
            "texts": {"facebook": "Detalii pe acidstudios.ro/dosare/oovio/ "
                                  "curând.",
                      "instagram": "Copy IG."}}


def test_link_cel_mai_adanc_cu_utm():
    url = gen_publer.link_din_text(_post(), "facebook")
    assert url == ("https://acidstudios.ro/dosare/oovio/"
                   "?utm_source=facebook&utm_medium=social"
                   "&utm_campaign=personal")


def test_fara_link_fara_comentariu():
    p = _post()
    p["texts"] = {"facebook": "Fără niciun link aici.", "instagram": "x"}
    assert gen_publer.link_din_text(p, "facebook") is None


def test_csv_reminder_pe_facebook(tmp_path, monkeypatch):
    monkeypatch.setattr(gen_publer, "OUT_DIR", str(tmp_path))
    gen_publer.scrie_csv("facebook", [_post()], [dt.date(2026, 8, 12)])
    with open(tmp_path / "publer-facebook.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["Date"] == "2026/08/12 19:15"
    assert rows[0]["Reminder Column"] == "Yes"
    assert rows[0]["Label"] == "calendar-personal"
    assert rows[0]["Alt text(s)"].startswith("Sava Alexandru — ")
    assert rows[0]["Comment(s)"].startswith("Detalii: ")


def test_csv_instagram_fara_reminder_fara_comentariu(tmp_path, monkeypatch):
    monkeypatch.setattr(gen_publer, "OUT_DIR", str(tmp_path))
    gen_publer.scrie_csv("instagram", [_post()], [dt.date(2026, 8, 12)])
    with open(tmp_path / "publer-instagram.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["Reminder Column"] == ""
    assert rows[0]["Comment(s)"] == ""


def test_filtreaza_emise():
    led = {"w1p1": {"exported": "2026-08-01"}}
    posts = [_post("w1p1"), _post("w1p2")]
    ramase = gen_publer.filtreaza_emise(posts, led, force=False)
    assert [p["id"] for p in ramase] == ["w1p2"]
    assert len(gen_publer.filtreaza_emise(posts, led, force=True)) == 2
