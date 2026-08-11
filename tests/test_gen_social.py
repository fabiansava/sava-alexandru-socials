import os

from PIL import Image

import gen_social
from config import ROOT


def _post(pillar="Educativ", image=None):
    return {"id": "w1p1", "num": 1, "week": 1, "title": "T", "image": image,
            "pillar": pillar, "ecou": None,
            "texts": {"facebook": "O primă frază suficient de lungă cât un "
                                  "titlu de postare reală.",
                      "instagram": "Copy IG."}}


def test_sablon_text_dimensiuni_si_fundal():
    img = gen_social.sablon_text(_post(), 1080, 1350)
    assert img.size == (1080, 1350)
    assert img.getpixel((3, 3)) == (10, 10, 12)   # fundal #0a0a0c


def test_sablon_foto_cu_imagine(tmp_path):
    cale = os.path.join(ROOT, "assets", "foto", "_test.jpg")
    Image.new("RGB", (1600, 1200), (90, 60, 30)).save(cale)
    try:
        img = gen_social.sablon_foto(_post("Parfum", "assets/foto/_test.jpg"),
                                     1080, 1080)
        assert img.size == (1080, 1080)
        # centrul-sus e fotografia, nu fundalul
        assert img.getpixel((540, 200)) != (10, 10, 12)
    finally:
        os.remove(cale)


def test_sablon_shot_fallback_fara_crash():
    img = gen_social.sablon_shot(_post("Proiect", "assets/foto/lipsa.png"),
                                 1080, 1080)
    assert img.size == (1080, 1080)
