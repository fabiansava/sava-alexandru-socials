import datetime as dt
from social_calendar import parse_social, parse_brand, titlu_grafic

FIXTURE = """# SĂPTĂMÂNA 1

## 📌 Post 1 — De ce am pornit CivicPulse
**Imagine:** — · **Pilon:** Ecou · **Ecou:** civic:w1p1

**Facebook**
```
Am pornit CivicPulse dintr-o frustrare simplă. Restul poveștii, în thread.
```
**Instagram**
```
Am pornit CivicPulse dintr-o frustrare simplă. #antreprenoriat #iasi
```

## 📌 Post 2 — Parfumul de birou
**Imagine:** `assets/foto/parfum-01.jpg` · **Pilon:** Parfum

**Facebook**
```
Parfumul cu care semnez fiecare întâlnire de business.
```
**Instagram**
```
Parfumul cu care semnez fiecare întâlnire. #parfum
```
"""

BRAND_FIXTURE = """# SĂPTĂMÂNA 1

## 📌 Post 1 — Om: fondatorul
**Imagine:** `images\\team\\sava.png` · **Data:** 2026-08-17 · **Pilon:** Om

**LinkedIn**
```
Text LinkedIn.
```
**Facebook**
```
În spatele Acid Studios e un singur om. Uite de ce contează asta.
```
**Instagram**
```
Text IG.
```
"""


def test_parse_personal():
    posts = parse_social(FIXTURE)
    assert [p["id"] for p in posts] == ["w1p1", "w1p2"]
    assert posts[0]["ecou"] == "civic:w1p1"
    assert posts[0]["image"] is None
    assert posts[1]["ecou"] is None
    assert posts[1]["image"] == "assets/foto/parfum-01.jpg"
    assert set(posts[0]["texts"]) == {"facebook", "instagram"}


def test_parse_brand_cu_data():
    posts = parse_brand(BRAND_FIXTURE)
    assert posts[0]["id"] == "w1p1"
    assert posts[0]["data"] == dt.date(2026, 8, 17)
    assert posts[0]["pillar"] == "Om"
    assert "linkedin" in posts[0]["texts"]


def test_titlu_grafic_prima_fraza_fara_emoji():
    posts = parse_social(FIXTURE)
    assert titlu_grafic(posts[0]) == "Am pornit CivicPulse dintr-o frustrare simplă."
