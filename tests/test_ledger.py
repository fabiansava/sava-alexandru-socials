import ledger


def test_ciclu_export_publicare():
    led = {}
    ledger.marcheaza_export(led, ["w1p1"], "2026-08-12")
    assert ledger.e_emis(led, "w1p1")
    assert not ledger.e_emis(led, "w1p2")
    ledger.marcheaza_publicat(led, "w1p1", ["facebook", "instagram"],
                              "2026-08-12")
    assert led["w1p1"]["published"]["instagram"] == "2026-08-12"


def test_save_load_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(ledger, "PATH", str(tmp_path / "posted.json"))
    led = {"w1p1": {"exported": "2026-08-12"}}
    ledger.save(led)
    assert ledger.load() == led


def test_load_fara_fisier(tmp_path, monkeypatch):
    monkeypatch.setattr(ledger, "PATH", str(tmp_path / "nu-exista.json"))
    assert ledger.load() == {}
