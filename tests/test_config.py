from config import CFG, ROOT
import os


def test_paleta_rgb():
    assert CFG["palette_rgb"]["accent"] == (232, 161, 60)
    assert CFG["palette_rgb"]["fundal"] == (10, 10, 12)


def test_cadenta_si_formate():
    assert CFG["cadence"]["weekdays"] == [1, 3]
    assert CFG["formats"]["ig-portret"] == [1080, 1350]
    assert "story" not in CFG["formats"]


def test_fonturi_pe_disc():
    for f in ("SpaceMono-700-latin.woff2", "Inter-400-latin-ext.woff2"):
        assert os.path.exists(os.path.join(ROOT, "fonts", f))
