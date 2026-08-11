# Personal Socials System — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sistem de postări programatice pentru paginile personale FB + IG (Sava Alexandru), portat din engine-ul civicpulse.ro, parametrizat prin `brand.json`, cu sync pe calendarele brandurilor.

**Architecture:** Compilator de conținut (fără runtime, fără API-uri): calendar Markdown → grafică PIL (paletă chihlimbar pe dark) → JPG-uri pe GitHub Pages → CSV bulk-import Publer (IG auto, FB reminder). Ledger `posted.json` previne re-emiterea. `gen_sync` citește calendarele Acid/Civic de pe disc și raportează ferestre + ecouri.

**Tech Stack:** Python 3.12, Pillow, fontTools (+brotli pentru woff2), pytest. Zero alte dependențe.

**Spec:** `docs/superpowers/specs/2026-08-11-personal-socials-design.md` — citește-l înainte de orice task.

## Global Constraints

- Paletă (exact): fundal `#0a0a0c` · text `#f5f5f0` · muted `#8a8a85` · accent `#e8a13c` · accent_deep `#b97a1e`.
- Formate generate: `ig-portret` 1080×1350, `patrat` 1080×1080. FĂRĂ `story`, FĂRĂ LinkedIn.
- Platforme: `instagram` (auto-publish, format ig-portret) și `facebook` (reminder, format patrat, link în primul comentariu).
- Cadență: Marți+Joi (`weekdays: [1, 3]`), ora `19:15`. Prima postare cade CHIAR pe `--start`.
- `Label` CSV: `calendar-personal`. Alt text prefix: `Sava Alexandru — `. UTM: `utm_medium=social&utm_campaign=personal`.
- Piloni: `Ecou`, `Proiect`, `Educativ`, `Personal`, `Parfum`. Piloni cu imagine obligatorie: `Proiect`, `Personal`, `Parfum`.
- Lint: max 5 hashtag-uri pe Instagram, 0 pe Facebook; max 2 emoji per copy; fără propoziții duplicate între posturi; ecou ≠ repost (nicio propoziție identică cu sursa); reguli portate din civic (hype, prețuri, partide, claim-uri CivicPulse inexistente).
- Repo-ul poate deveni public → nimic ne-publicabil în el (fără date clienți, telefoane, strategie sensibilă).
- Nu se modifică NIMIC în `../civicpulse.ro` sau `../acidstudios.ro` — sunt doar surse de citit.
- Deviere de la spec §3 (motivată): fișierele tools folosesc underscore (`gen_social.py`, nu `gen-social.py`) ca să fie importabile în teste. CLI identic.
- Toate scripturile: encoding UTF-8, mesaje CLI în română (stilul civic).
- Sursele de portat (citește-le, nu le ghici): `C:\Users\allex\OneDrive\Desktop\civicpulse.ro\tools\social_calendar.py`, `...\tools\gen-social.py`, `...\tools\gen-publer.py`.

---

### Task 1: Schelet repo + brand.json + config loader

**Files:**
- Create: `.gitignore`, `.nojekyll`, `requirements.txt`, `brand.json`, `tools/config.py`, `tests/conftest.py`, `tests/test_config.py`
- Create: `fonts/` (12 woff2 copiate), `assets/foto/.gitkeep`, `calendar/.gitkeep`, `state/.gitkeep`, `images/social/.gitkeep`

**Interfaces:**
- Produces: `config.ROOT` (str, rădăcina repo), `config.CFG` (dict: brand.json + cheia derivată `palette_rgb: dict[str, tuple[int,int,int]]`), `config.CALENDAR` (str, calea calendarului).

- [ ] **Step 1: Structură + fișiere statice**

```powershell
Copy-Item "C:\Users\allex\OneDrive\Desktop\civicpulse.ro\fonts\*.woff2" -Destination fonts\ 
New-Item -ItemType File .nojekyll
```

`.gitignore`:

```
out/
__pycache__/
*.pyc
.pytest_cache/
```

`.nojekyll` = fișier gol (GitHub Pages fără procesare Jekyll).

- [ ] **Step 2: brand.json** (conținut integral):

```json
{
  "brand": "Sava Alexandru",
  "wordmark": ["S", "_", "A"],
  "handle": "@sava.alexandrul",
  "alt_prefix": "Sava Alexandru — ",
  "label": "calendar-personal",
  "base_url": "https://PLACEHOLDER.github.io/sava-alexandru-socials/images/social",
  "palette": {
    "fundal": "#0a0a0c", "text": "#f5f5f0", "muted": "#8a8a85",
    "accent": "#e8a13c", "accent_deep": "#b97a1e"
  },
  "fonts": { "sans": "Inter", "mono": "SpaceMono", "cache_dir": "~/.cache/sava-fonts" },
  "formats": { "ig-portret": [1080, 1350], "patrat": [1080, 1080] },
  "platforms": {
    "instagram": { "format": "ig-portret", "reminder_value": "", "link_in_comment": false },
    "facebook":  { "format": "patrat", "reminder_value": "Yes", "link_in_comment": true }
  },
  "cadence": { "time": "19:15", "weekdays": [1, 3] },
  "pillars": {
    "Ecou": "text", "Proiect": "shot", "Educativ": "text",
    "Personal": "foto", "Parfum": "foto"
  },
  "pillars_need_image": ["Proiect", "Personal", "Parfum"],
  "link_domains": ["acidstudios.ro", "civicpulseai.ro"],
  "sync_sources": {
    "acid":  { "calendar": "../acidstudios.ro/context/strategy/calendar-social.md",
               "cadence": { "time": "18:30", "weekdays": [0, 2, 4] }, "start": null },
    "civic": { "calendar": "../civicpulse.ro/context/strategy/calendar-social.md",
               "cadence": { "time": "08:45", "weekdays": [0, 2, 4] }, "start": null }
  }
}
```

`reminder_value` = valoarea scrisă în coloana `Reminder Column` a CSV-ului (punct unic de editare dacă Publer cere alt literal — vezi riscul din spec §14).

- [ ] **Step 3: Test failing** — `tests/conftest.py`:

```python
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
```

`tests/test_config.py`:

```python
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
```

- [ ] **Step 4: Rulează** `python -m pytest tests/test_config.py -v` → FAIL (`No module named 'config'`).

- [ ] **Step 5: Implementare** — `tools/config.py` (integral):

```python
#!/usr/bin/env python3
"""config.py — încarcă brand.json, sursa unică de adevăr a brandului personal.

Închide defectul moștenit din acid/civic: token-urile de brand erau
triplicate în CSS + două scripturi, sincronizate printr-un comentariu.
Aici orice generator citește EXCLUSIV din brand.json.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALENDAR = os.path.join(ROOT, "calendar", "calendar-social.md")


def _hex_rgb(culoare):
    c = culoare.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _load():
    with open(os.path.join(ROOT, "brand.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["palette_rgb"] = {k: _hex_rgb(v) for k, v in cfg["palette"].items()}
    return cfg


CFG = _load()
```

- [ ] **Step 6: Dependențe pinuite**

```powershell
python -m pip install Pillow fonttools brotli pytest
python -m pip freeze | Select-String -Pattern '^(pillow|fonttools|brotli|pytest)==' -CaseSensitive:$false | ForEach-Object { $_.Line } | Set-Content requirements.txt
```

`brotli` e obligatoriu: fontTools nu deschide woff2 fără el.

- [ ] **Step 7: Rulează** `python -m pytest tests/ -v` → PASS (3 teste).

- [ ] **Step 8: Commit** `git add -A && git commit -m "feat: schelet repo + brand.json + config loader"`

---

### Task 2: schedule.py — cadența

**Files:**
- Create: `tools/schedule.py`, `tests/test_schedule.py`

**Interfaces:**
- Consumes: nimic.
- Produces: `schedule.program(start: datetime.date, n: int, weekdays: list[int]) -> list[datetime.date]` — n date, prima CHIAR pe `start`, restul pe zilele din `weekdays` (0=Luni). Folosit de `gen_publer` (cadența personală) și `gen_sync` (reconstrucția datelor brandurilor).

- [ ] **Step 1: Test failing** — `tests/test_schedule.py`:

```python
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
```

- [ ] **Step 2: Rulează** `python -m pytest tests/test_schedule.py -v` → FAIL.

- [ ] **Step 3: Implementare** — `tools/schedule.py` (integral; algoritmul civic `gen-publer.py:65-74` cu `weekdays` parametru):

```python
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
```

- [ ] **Step 4: Rulează** → PASS. **Step 5: Commit** `git add -A && git commit -m "feat: schedule.program cu cadenta parametrizata"`

---

### Task 3: social_calendar.py — parser (personal + brand)

**Files:**
- Create: `tools/social_calendar.py`, `tests/test_parser.py`

**Interfaces:**
- Consumes: `config.CFG`, `config.ROOT`, `config.CALENDAR`.
- Produces:
  - `parse_social(md: str) -> list[dict]` — chei per post: `id` (`"w1p1"`), `num`, `week`, `title`, `image` (str|None), `pillar`, `ecou` (str|None, ex. `"civic:w1p1"`), `texts` (dict cu chei `facebook`/`instagram`).
  - `parse_brand(md: str) -> list[dict]` — pentru calendarele Acid/Civic: `id`, `num`, `week`, `title`, `pillar` (str|None), `data` (datetime.date|None, din meta `**Data:**` dacă există), `texts` (poate include `linkedin`).
  - `read_calendar() -> str` — conținutul `config.CALENDAR`.
  - `titlu_grafic(post) -> str` — prima frază din copy-ul FB, fără emoji, max ~110 caractere.

Formatul personal al meta-liniei (extinde META_RE civic — `Demo` dispare, `Ecou` apare):

```
**Imagine:** `assets/foto/parfum-01.jpg` · **Pilon:** Parfum
**Imagine:** — · **Pilon:** Ecou · **Ecou:** civic:w1p1
```

- [ ] **Step 1: Test failing** — `tests/test_parser.py`:

```python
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
```

- [ ] **Step 2: Rulează** → FAIL (`No module named 'social_calendar'`).

- [ ] **Step 3: Implementare.** Pornește de la `C:\Users\allex\OneDrive\Desktop\civicpulse.ro\tools\social_calendar.py` (copiază-l), apoi:

1. Înlocuiește importul `_shared` + `STRATEGY_DIR` + `read_doc` cu:

```python
from config import CFG, ROOT, CALENDAR


def read_calendar():
    return io.open(CALENDAR, encoding="utf-8").read()
```

2. Înlocuiește `META_RE` (Demo → Ecou) și adaugă regexurile brand:

```python
META_RE = re.compile(
    r"^\*\*Imagine:\*\*\s*(?:`([^`]+)`|—)\s*·\s*\*\*Pilon:\*\*\s*([^·\n]+?)"
    r"(?:\s*·\s*\*\*Ecou:\*\*\s*([a-z]+:w\d+p\d+))?\s*$",
    re.M,
)
# Calendarele brand (acid/civic): meta-linii diferite între ele; extragem
# tolerant, câmp cu câmp, nu cu un singur regex de linie.
BRAND_PILON_RE = re.compile(r"\*\*Pilon:\*\*\s*([^·\n]+)")
BRAND_DATA_RE = re.compile(r"\*\*Data:\*\*\s*(\d{4}-\d{2}-\d{2})")
```

3. `PLATFORMS = ("facebook", "instagram")` și `PILONI = set(CFG["pillars"])`. `PLATFORM_RE` rămâne neschimbat (acceptă și LinkedIn — necesar pentru `parse_brand`).

4. În `parse_social`: șterge tot ce ține de `demo` (`demo_flag`, cheia `"demo"`) și adaugă `"ecou": meta.group(3) if meta else None`.

5. Adaugă `parse_brand` (după `parse_social`):

```python
def parse_brand(md):
    """Parser tolerant pentru calendarele Acid/Civic — doar ce-i trebuie
    sync-ului: id, titlu, pilon, dată planificată (dacă există), texte."""
    import datetime as dt
    week_offsets = [(m.start(), int(m.group(1))) for m in WEEK_RE.finditer(md)]
    heads = list(POST_RE.finditer(md))
    posts = []
    for i, head in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(md)
        body = md[head.start():end]
        earlier = [w for off, w in week_offsets if off < head.start()]
        week = earlier[-1] if earlier else None
        pilon = BRAND_PILON_RE.search(body)
        data = BRAND_DATA_RE.search(body)
        posts.append({
            "id": f"w{week}p{int(head.group(1))}",
            "num": int(head.group(1)),
            "week": week,
            "title": head.group(2).strip(),
            "pillar": pilon.group(1).strip() if pilon else None,
            "data": dt.date.fromisoformat(data.group(1)) if data else None,
            "texts": {n.lower(): t.strip()
                      for n, t in PLATFORM_RE.findall(body)},
        })
    return posts
```

6. `titlu_grafic` rămâne identic cu originalul civic (`social_calendar.py:157-176`).
7. Șterge deocamdată `INTERZISE`, `lint_text`, `lint_post`, `validate_social` — vin în Task 4 (fișierul trebuie să ruleze fără ele; testele din Task 3 nu le ating).

- [ ] **Step 4: Rulează** `python -m pytest tests/test_parser.py -v` → PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "feat: parser calendar personal (Ecou) + parser tolerant calendare brand"`

---

### Task 4: Lint conformitate + anti-spam + ecou

**Files:**
- Modify: `tools/social_calendar.py`
- Create: `tests/test_lint.py`

**Interfaces:**
- Consumes: `parse_social`, `parse_brand`, `CFG["sync_sources"]`, `CFG["pillars_need_image"]`.
- Produces:
  - `validate_social(posts, surse_ecou=None) -> list[str]` — listă de erori; goală = publicabil. `surse_ecou`: dict `"civic:w1p1" -> list[str]` (textele postului de brand); `None` = verificările de ecou raportează doar formatul.
  - `incarca_surse_ecou() -> dict[str, list[str]]` — citește calendarele din `CFG["sync_sources"]` de pe disc; sursă inaccesibilă → dict fără intrările ei (validate o raportează).
  - `lint_text(text) -> list[str]`, `lint_post(post) -> list[str]`.

- [ ] **Step 1: Test failing** — `tests/test_lint.py`:

```python
from social_calendar import lint_text, validate_social, parse_social


def _post(pid="w1p1", pillar="Educativ", fb="Text de test complet normal.",
          ig="Text de test complet normal.", image=None, ecou=None):
    num = int(pid.split("p")[1])
    week = int(pid.split("p")[0][1:])
    return {"id": pid, "num": num, "week": week, "title": "T", "image": image,
            "pillar": pillar, "ecou": ecou,
            "texts": {"facebook": fb, "instagram": ig}}


def test_limbaj_normal_trece():
    p = _post(fb="Am lansat un proiect nou pentru un client din Iași.",
              ig="Am lansat un proiect nou. #proiect #iasi")
    assert validate_social([p]) == []


def test_hype_si_pret_pica():
    assert lint_text("Un produs revoluționar") != []
    assert lint_text("costă 500 lei") != []
    assert lint_text("PSD a votat") != []
    assert lint_text("primești raport PDF") != []


def test_hashtag_fb_interzis_ig_max_5():
    p = _post(fb="Text cu #hashtag pe Facebook.")
    assert any("hashtag" in e for e in validate_social([p]))
    p2 = _post(ig="Text. #a #b #c #d #e #f")
    assert any("hashtag" in e for e in validate_social([p2]))


def test_max_2_emoji():
    p = _post(fb="Trei emoji 😀😀😀 e prea mult.")
    assert any("emoji" in e for e in validate_social([p]))


def test_propozitii_duplicate_intre_posturi():
    fraza = "Aceasta este exact aceeași propoziție lungă repetată."
    posts = [_post("w1p1", fb=fraza), _post("w1p2", fb=fraza)]
    assert any("duplicat" in e for e in validate_social(posts))


def test_pilon_foto_cere_imagine():
    p = _post(pillar="Parfum", image=None)
    assert any("imagine" in e.lower() for e in validate_social([p]))


def test_ecou_fara_meta_pica():
    p = _post(pillar="Ecou", ecou=None)
    assert any("Ecou" in e for e in validate_social([p]))


def test_ecou_repost_pica_parafraza_trece():
    fraza = "În spatele Acid Studios e un singur om și asta contează."
    surse = {"acid:w1p1": [fraza + " Restul textului de brand."]}
    repost = _post(pillar="Ecou", ecou="acid:w1p1", fb=fraza)
    assert any("repost" in e for e in validate_social([repost], surse))
    parafraza = _post(pillar="Ecou", ecou="acid:w1p1",
                      fb="Ce nu se vede din afară: de ce am rămas un singur om.")
    erori = validate_social([parafraza], surse)
    assert not any("repost" in e for e in erori)


def test_ecou_sursa_inexistenta_pica():
    p = _post(pillar="Ecou", ecou="acid:w9p9")
    assert any("sursa" in e.lower() for e in validate_social([p], {}))
```

- [ ] **Step 2: Rulează** → FAIL (`cannot import name 'lint_text'`).

- [ ] **Step 3: Implementare** — adaugă în `tools/social_calendar.py` (după `parse_brand`):

```python
# ---------------------------------------------------------------------------
# Lint. Regulile de conformitate sunt portate din civicpulse (produs-realitate
# §NU) — postările personale vorbesc despre CivicPulse, deci aceleași claim-uri
# interzise se aplică. Partidele: case-SENSITIVE intenționat („aur", „pot").
_I = re.IGNORECASE
INTERZISE = [
    ("rapoarte PDF nu există în produsul CivicPulse",
     re.compile(r"\bpdf\b", _I)),
    ("alerte pe email/SMS nu există în CivicPulse",
     re.compile(r"(alert|notific|raport|digest|trimit)\w*[^.\n]{0,40}?"
                r"\b(e-?mail|sms)\b", _I)),
    ("digest pe email nu există",
     re.compile(r"\bdigest\b", _I)),
    ("social listening nu există",
     re.compile(r"\bsocial\s*listening\b", _I)),
    ("partide reale nu se numesc în materiale publice",
     re.compile(r"\b(PSD|PNL|USR|AUR|UDMR|UNPR|POT|SOS)\b")),
    ("prețurile nu se publică",
     re.compile(r"\d[\d.,]*\s*(lei|ron|eur|euro|€)\b", _I)),
    ("limbaj de abur",
     re.compile(r"revoluționar|de ultimă generație|🚀", _I)),
]

HASHTAG_RE = re.compile(r"#\w+")
EMOJI_RE = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]")
ECOU_RE = re.compile(r"^(acid|civic):w\d+p\d+$")
MAX_HASHTAG_IG = 5
MAX_EMOJI = 2


def lint_text(text):
    """Lista abaterilor de conformitate. Goală = curat."""
    abateri = []
    for eticheta, regex in INTERZISE:
        m = regex.search(text)
        if m:
            abateri.append(f"{eticheta}: «{m.group(0)}»")
    return abateri


def lint_post(post):
    abateri = []
    for camp in [post["title"]] + list(post["texts"].values()):
        abateri += lint_text(camp)
    fb = post["texts"].get("facebook", "")
    ig = post["texts"].get("instagram", "")
    if HASHTAG_RE.search(fb):
        abateri.append("hashtag pe Facebook (regula: zero)")
    if len(HASHTAG_RE.findall(ig)) > MAX_HASHTAG_IG:
        abateri.append(f"peste {MAX_HASHTAG_IG} hashtag-uri pe Instagram")
    for nume, text in post["texts"].items():
        if len(EMOJI_RE.findall(text)) > MAX_EMOJI:
            abateri.append(f"peste {MAX_EMOJI} emoji în copy-ul de {nume}")
    return abateri


def _propozitii(text):
    """Propozițiile normalizate (≥25 caractere) — baza dedup-ului."""
    fara_tag = HASHTAG_RE.sub("", text)
    brute = re.split(r"[.!?…]+", fara_tag)
    return {re.sub(r"\W+", " ", p).strip().lower()
            for p in brute if len(p.strip()) >= 25}


def incarca_surse_ecou():
    """Textele posturilor de brand, indexate `sursa:id`. Calendarele lipsă
    de pe disc sunt sărite — validate_social le raportează ca sursă lipsă."""
    surse = {}
    for nume, src in CFG["sync_sources"].items():
        cale = os.path.normpath(os.path.join(ROOT, src["calendar"]))
        if not os.path.exists(cale):
            continue
        for p in parse_brand(io.open(cale, encoding="utf-8").read()):
            surse[f"{nume}:{p['id']}"] = list(p["texts"].values())
    return surse


def validate_social(posts, surse_ecou=None):
    """Structură + conformitate + anti-spam. Listă de erori; goală = OK."""
    erori = []
    if not posts:
        return ["calendarul nu conține nicio postare parsabilă"]

    vazute, fraze_vazute = set(), {}
    for p in posts:
        eticheta = f"Post {p['num']} (săpt. {p['week']})"
        if p["id"] in vazute:
            erori.append(f"{eticheta}: id duplicat {p['id']}")
        vazute.add(p["id"])
        if p["week"] is None:
            erori.append(f"{eticheta}: nu e sub un heading «# SĂPTĂMÂNA N»")
        if p["pillar"] not in PILONI:
            erori.append(f"{eticheta}: pilon necunoscut «{p['pillar']}» "
                         f"(valide: {', '.join(sorted(PILONI))})")
        for plat in PLATFORMS:
            if not p["texts"].get(plat):
                erori.append(f"{eticheta}: lipsește textul pentru {plat}")
        if p["pillar"] in CFG["pillars_need_image"] and not p["image"]:
            erori.append(f"{eticheta}: pilonul {p['pillar']} cere o imagine")
        if p["image"] and not os.path.exists(os.path.join(ROOT, p["image"])):
            erori.append(f"{eticheta}: imaginea nu există: {p['image']}")

        # Ecou: meta obligatorie, format valid, sursă existentă, nu repost.
        if p["pillar"] == "Ecou":
            if not p["ecou"]:
                erori.append(f"{eticheta}: pilonul Ecou cere meta **Ecou:**")
            elif not ECOU_RE.match(p["ecou"]):
                erori.append(f"{eticheta}: format Ecou invalid «{p['ecou']}»")
            elif surse_ecou is not None:
                if p["ecou"] not in surse_ecou:
                    erori.append(f"{eticheta}: sursa ecou «{p['ecou']}» nu "
                                 "există în calendarul brandului")
                else:
                    ale_sursei = set()
                    for t in surse_ecou[p["ecou"]]:
                        ale_sursei |= _propozitii(t)
                    ale_mele = set()
                    for t in p["texts"].values():
                        ale_mele |= _propozitii(t)
                    if ale_mele & ale_sursei:
                        erori.append(f"{eticheta}: repost — propoziție "
                                     "identică cu postul de brand sursă")

        # dedup între posturile personale
        for fraza in {f for t in p["texts"].values() for f in _propozitii(t)}:
            if fraza in fraze_vazute:
                erori.append(f"{eticheta}: propoziție duplicată cu "
                             f"{fraze_vazute[fraza]}")
            else:
                fraze_vazute[fraza] = p["id"]

        for abatere in lint_post(p):
            erori.append(f"{eticheta}: {abatere}")
    return erori
```

- [ ] **Step 4: Rulează** `python -m pytest tests/ -v` → PASS (toate).
- [ ] **Step 5: Commit** `git add -A && git commit -m "feat: lint conformitate + anti-spam + reguli ecou"`

---

### Task 5: ledger.py + mark_posted.py

**Files:**
- Create: `tools/ledger.py`, `tools/mark_posted.py`, `tests/test_ledger.py`

**Interfaces:**
- Consumes: `config.ROOT`.
- Produces: `ledger.load() -> dict`, `ledger.save(data)`, `ledger.e_emis(led, pid) -> bool`, `ledger.marcheaza_export(led, pids, azi_iso)`, `ledger.marcheaza_publicat(led, pid, platforme, data_iso)`. Fișier: `state/posted.json`, formatul din spec §8. CLI: `python tools/mark_posted.py w1p1 w1p2 [--platform facebook|instagram|all]`.

- [ ] **Step 1: Test failing** — `tests/test_ledger.py`:

```python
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
```

- [ ] **Step 2: Rulează** → FAIL.

- [ ] **Step 3: Implementare** — `tools/ledger.py` (integral):

```python
#!/usr/bin/env python3
"""ledger.py — starea publicării. Închide gap-ul --skip N din acid/civic:
re-rularea gen_publer nu mai poate re-emite postări deja exportate."""
import json
import os

from config import ROOT

PATH = os.path.join(ROOT, "state", "posted.json")


def load():
    if not os.path.exists(PATH):
        return {}
    with open(PATH, encoding="utf-8") as f:
        return json.load(f)


def save(data):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def e_emis(led, pid):
    """True dacă postul a fost deja exportat sau publicat."""
    intrare = led.get(pid, {})
    return bool(intrare.get("exported") or intrare.get("published"))


def marcheaza_export(led, pids, azi_iso):
    for pid in pids:
        led.setdefault(pid, {})["exported"] = azi_iso


def marcheaza_publicat(led, pid, platforme, data_iso):
    pub = led.setdefault(pid, {}).setdefault("published", {})
    for pl in platforme:
        pub[pl] = data_iso
```

`tools/mark_posted.py` (integral):

```python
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
```

- [ ] **Step 4: Rulează** `python -m pytest tests/test_ledger.py -v` → PASS.
- [ ] **Step 5: Commit** `git add -A && git commit -m "feat: ledger posted.json + mark_posted CLI"`

---

### Task 6: gen_social.py — grafica (text / shot / foto)

**Files:**
- Create: `tools/gen_social.py`, `tests/test_gen_social.py`

**Interfaces:**
- Consumes: `config.CFG` (palette_rgb, formats, pillars, fonts), `social_calendar` (parse_social, read_calendar, titlu_grafic, validate_social, incarca_surse_ecou).
- Produces: PNG-uri `out/social/{id}-{format}.png`; funcții `sablon_text(post, w, h)`, `sablon_shot(post, w, h)`, `sablon_foto(post, w, h)` → `PIL.Image`. CLI: `python tools/gen_social.py [--post N] [--list]`.

- [ ] **Step 1: Test failing** — `tests/test_gen_social.py`:

```python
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
```

- [ ] **Step 2: Rulează** → FAIL.

- [ ] **Step 3: Implementare.** Copiază `C:\Users\allex\OneDrive\Desktop\civicpulse.ro\tools\gen-social.py` → `tools/gen_social.py`, apoi aplică EXACT aceste modificări:

1. **Docstring + importuri:** păstrează structura; înlocuiește blocul de importuri locale cu:

```python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import CFG, ROOT  # noqa: E402
from social_calendar import (  # noqa: E402
    incarca_surse_ecou, parse_social, read_calendar, titlu_grafic,
    validate_social,
)
```

2. **Constantele de brand** (înlocuiește liniile `BONE`…`DANGER`, `CACHE`, `FORMATE`, `SABLON_DUPA_PILON`):

```python
_P = CFG["palette_rgb"]
FUNDAL = _P["fundal"]          # #0a0a0c — dark, cald
TEXT = _P["text"]              # #f5f5f0
MUTED = _P["muted"]            # #8a8a85
ACCENT = _P["accent"]          # #e8a13c — chihlimbar
ACCENT_DEEP = _P["accent_deep"]  # #b97a1e

CACHE = os.path.expanduser(CFG["fonts"]["cache_dir"])
IESIRE = os.path.join(ROOT, "out", "social")
FORMATE = {k: tuple(v) for k, v in CFG["formats"].items()}
SABLON_DUPA_PILON = CFG["pillars"]
```

3. **`font()`, `rupe()`, `incadreaza()`, `deseneaza_titlu()`, `_inalt_subsol()`** — neschimbate (sunt brand-agnostice).

4. **`grila()`** — hairline-uri deschise pe fundal închis: `fill=TEXT + (7,)` în loc de `INK + (7,)`.

5. **`eticheta()`** — chip chihlimbar pe dark:

```python
def eticheta(d, x, y, text, f):
    """Chip dreptunghiular cu tracking mono — eyebrow-ul brandului."""
    spatiat = " ".join(text.upper())
    lat = d.textlength(spatiat, font=f)
    inalt = f.size + 20
    d.rectangle([x, y, x + lat + 36, y + inalt],
                fill=ACCENT + (26,), outline=ACCENT_DEEP + (150,), width=1)
    d.text((x + 18, y + inalt / 2), spatiat, font=f, fill=ACCENT, anchor="lm")
    return inalt
```

6. **Șterge `badge_demo()`** și toate apelurile `if post["demo"]: badge_demo(...)` (3 locuri) — sistemul personal n-are date demo.

7. **`wordmark()`** — segmentele vin din config (`["S", "_", "A"]`), underscore-ul chihlimbar:

```python
def wordmark(d, x, y, marime):
    """S_A cu underscore chihlimbar — semnătura personală."""
    f = font("SpaceMono-700", marime)
    cx = x
    for i, bucata in enumerate(CFG["wordmark"]):
        culoare = ACCENT if bucata == "_" else TEXT
        d.text((cx, y), bucata, font=f, fill=culoare)
        cx += d.textlength(bucata, font=f)
    return f.size
```

8. **`subsol()`** — dreapta afișează handle-ul, nu domeniul: `d.text(..., CFG["handle"], font=f_url, fill=MUTED, anchor="rm")`.

9. **`panou_captura()`** — umbra `fill=ACCENT`, bordura `outline=TEXT` (era `ACID`/`INK`). Restul identic, inclusiv `ancora="stanga"`.

10. **`sablon_shot`, `_shot_orizontal`, `sablon_text`** — păstrează logica; înlocuiește `BONE`→`FUNDAL`, `INK`→`TEXT` (titluri), `ACID`→`ACCENT` (bara de sub titlu din `sablon_text`). `_shot_orizontal` rămâne — se declanșează doar la `w > h * 1.2`, deci nu pe formatele curente, dar costă zero și ține portarea 1:1.

11. **Șterge `sablon_radar`** (pilonul Radar nu există aici) și adaugă `sablon_foto`:

```python
def sablon_foto(post, w, h):
    """Fotografie full-bleed cover-crop, gradient întunecat jos, titlu peste.
    Șablonul pilonilor Personal și Parfum — fotografia E mesajul."""
    baza = min(w, h)
    img = Image.new("RGB", (w, h), FUNDAL)
    cale = os.path.join(ROOT, post["image"].lstrip("/")) if post["image"] else ""
    if cale and os.path.exists(cale):
        foto = Image.open(cale).convert("RGB")
        r = max(w / foto.width, h / foto.height)
        foto = foto.resize((round(foto.width * r), round(foto.height * r)),
                           Image.LANCZOS)
        st = (foto.width - w) // 2
        sus = (foto.height - h) // 2
        img.paste(foto.crop((st, sus, st + w, sus + h)), (0, 0))

    # gradient spre FUNDAL pe jumătatea de jos — lizibilitatea titlului
    grad = Image.new("L", (1, h), 0)
    for y in range(h):
        t = max(0.0, y / h - 0.45) / 0.55
        grad.putpixel((0, y), int(235 * t))
    img.paste(Image.new("RGB", (w, h), FUNDAL), (0, 0),
              grad.resize((w, h)))

    d = ImageDraw.Draw(img, "RGBA")
    marja = int(baza * 0.075)
    f_et = font("SpaceMono-400", max(13, int(baza * 0.017)))
    eticheta(d, marja, marja, post["pillar"], f_et)

    inalt_jos = _inalt_subsol(baza)
    f_tit, linii = incadreaza(d, titlu_grafic(post), "SpaceMono-700",
                              w - 2 * marja, int(baza * 0.30),
                              int(baza * 0.06), int(baza * 0.036))
    inalt_titlu = len(linii) * int(f_tit.size * LH)
    y = h - marja - inalt_jos - int(baza * 0.04) - inalt_titlu
    deseneaza_titlu(d, linii, f_tit, marja, y, culoare=TEXT)
    subsol(d, w, h, marja, baza)
    return img


SABLOANE = {"shot": sablon_shot, "text": sablon_text, "foto": sablon_foto}
```

12. **`main()`** — `parse_social(read_calendar())` în loc de `read_doc(...)`; validarea devine `erori = validate_social(posts, incarca_surse_ecou())`; scoate coloana `demo` din `--list`.

- [ ] **Step 4: Rulează** `python -m pytest tests/test_gen_social.py -v` → PASS.

- [ ] **Step 5: Verificare vizuală obligatorie** — generează un specimen din fiecare șablon și deschide-le:

```powershell
python -c "import sys; sys.path.insert(0,'tools'); import gen_social as g; from PIL import Image; import os; os.makedirs('out/social', exist_ok=True); p={'id':'spec','num':1,'week':1,'title':'T','image':None,'pillar':'Educativ','ecou':None,'texts':{'facebook':'Ce am învățat construind două firme în paralel, fără investitori.','instagram':'x'}}; g.sablon_text(p,1080,1350).save('out/social/specimen-text.png')"
Start-Process out\social\specimen-text.png
```

Criterii: fundal aproape-negru cald, titlu Space Mono alb-cald lizibil, chip pilon chihlimbar, `S_A` jos-stânga cu underscore chihlimbar, `@sava.alexandrul` jos-dreapta muted. Dacă ceva arată strâmb (contrast, poziții), corectează înainte de commit.

- [ ] **Step 6: Commit** `git add -A && git commit -m "feat: gen_social — sabloane text/shot/foto pe paleta chihlimbar"`

---

### Task 7: gen_publer.py — CSV + ledger

**Files:**
- Create: `tools/gen_publer.py`, `tests/test_gen_publer.py`

**Interfaces:**
- Consumes: `config.CFG`, `schedule.program`, `ledger.*`, `social_calendar.*`.
- Produces: `out/social/publer-facebook.csv`, `out/social/publer-instagram.csv`; JPG-uri `images/social/{id}-{platforma}.jpg`; funcții `scrie_csv(platforma, posts, date_list) -> str`, `link_din_text(post, platforma) -> str|None`, `alt_text(post) -> str`, `exporta_jpg(posts)`. CLI: `python tools/gen_publer.py [--start YYYY-MM-DD] [--dates ...] [--no-images] [--force]`.

- [ ] **Step 1: Test failing** — `tests/test_gen_publer.py`:

```python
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
```

- [ ] **Step 2: Rulează** → FAIL.

- [ ] **Step 3: Implementare.** Copiază `C:\Users\allex\OneDrive\Desktop\civicpulse.ro\tools\gen-publer.py` → `tools/gen_publer.py`, apoi:

1. **Importuri:** înlocuiește `_shared`/`social_calendar` cu:

```python
from config import CFG, ROOT  # noqa: E402
from schedule import program as _program  # noqa: E402
import ledger  # noqa: E402
from social_calendar import (  # noqa: E402
    incarca_surse_ecou, parse_social, read_calendar, validate_social,
)
```

2. **Constantele** (înlocuiesc `BAZA_URL`…`PLATFORME`):

```python
BAZA_URL = CFG["base_url"]
IMG_DIR = os.path.join(ROOT, "images", "social")
OUT_DIR = os.path.join(ROOT, "out", "social")
ORA = CFG["cadence"]["time"]
ZILE = CFG["cadence"]["weekdays"]
PLATFORME = {nume: p["format"] for nume, p in CFG["platforms"].items()}
DOMENII_RE = re.compile(
    r"(" + "|".join(d.replace(".", r"\.") for d in CFG["link_domains"]) + r")"
    r"(/[a-zA-Z0-9\-/\.]*)")
```

`HEADERS` rămâne neatins (contractul Publer).

3. **Șterge funcția `program` locală**; unde era apelată folosește `_program(start, n, ZILE)`.

4. **`link_din_text`** — ambele domenii, fallback `None` (nu homepage — brandul personal n-are site):

```python
def link_din_text(post, platform):
    """Cea mai adâncă adresă acidstudios.ro / civicpulseai.ro menționată
    în oricare copy; None dacă postul n-are link — nu forțăm unul."""
    gasit = None
    for t in post["texts"].values():
        for m in DOMENII_RE.finditer(t):
            cand = m.group(1) + m.group(2)
            if gasit is None or len(cand) > len(gasit):
                gasit = cand
    if not gasit:
        return None
    return (f"https://{gasit}?utm_source={platform}"
            f"&utm_medium=social&utm_campaign=personal")
```

5. **`alt_text`** — prefixul din config: `return f"{CFG['alt_prefix']}{post['pillar']}: {t}"`.

6. **`exporta_jpg`** — neschimbat (primește deja lista filtrată — versiunea civic).

7. **`scrie_csv`** — comentariul și reminder-ul din config:

```python
        for p, data in zip(posts, date_list):
            media = f"{BAZA_URL}/{p['id']}-{platform}.jpg"
            text = p["texts"][platform].strip()
            plat_cfg = CFG["platforms"][platform]
            link = link_din_text(p, platform)
            comentariu = (f"Detalii: {link}"
                          if plat_cfg["link_in_comment"] and link else "")
            rand = {
                "Date": f"{data:%Y/%m/%d} {ORA}",
                "Text": text,
                "Link": "",
                "Media URL": media,
                "Title": "",
                "Label": CFG["label"],
                "Alt text(s)": alt_text(p),
                "Comment(s)": comentariu,
                "Pin board, FB album, or Google category": "",
                "Post subtype": "",
                "CTA": "",
                "Reminder Column": plat_cfg["reminder_value"],
            }
            w.writerow([rand[h] for h in HEADERS])
```

8. **Adaugă `filtreaza_emise`** și rescrie `main()` — `--skip` dispare, apare `--force`:

```python
def filtreaza_emise(posts, led, force):
    """Fără postările deja emise (ledger). --force le lasă pe toate."""
    if force:
        return posts
    sarite = [p["id"] for p in posts if ledger.e_emis(led, p["id"])]
    if sarite:
        print(f"  sar {len(sarite)} postări din ledger: {', '.join(sarite)}"
              " (folosește --force ca să le re-emiți)")
    return [p for p in posts if not ledger.e_emis(led, p["id"])]
```

În `main()`: argumentul `--skip` se șterge; se adaugă `ap.add_argument("--force", action="store_true", help="include și postările deja emise din ledger")`. După validare: `led = ledger.load()`, `posts = filtreaza_emise(posts, led, a.force)`, și dacă `not posts: print("  nimic de emis — totul e în ledger"); return 0`. Validarea: `erori = validate_social(posts, incarca_surse_ecou())` pe TOATE posturile, înainte de filtrare. După scrierea CSV-urilor:

```python
    ledger.marcheaza_export(led, [p["id"] for p in posts],
                            dt.date.today().isoformat())
    ledger.save(led)
```

Mesajele finale devin:

```python
    print("\nUrmătorii pași:")
    print("  1. git push (GitHub Pages publică imaginile — pot dura ~1 min)")
    print("  2. Publer → Bulk → publer-instagram.csv în contul IG,")
    print("     publer-facebook.csv în profilul FB (posturi-reminder)")
    print("  3. după publicare: python tools/mark_posted.py <id-uri>")
```

- [ ] **Step 4: Rulează** `python -m pytest tests/ -v` → PASS (toată suita).
- [ ] **Step 5: Commit** `git add -A && git commit -m "feat: gen_publer — CSV IG+FB(reminder), ledger, UTM personal"`

---

### Task 8: gen_sync.py — raportul de sincronizare

**Files:**
- Create: `tools/gen_sync.py`, `tests/test_sync.py`

**Interfaces:**
- Consumes: `config.CFG["sync_sources"]`, `schedule.program`, `social_calendar.parse_brand`, `parse_social`, `read_calendar`.
- Produces: `out/sync-report.md`; funcții `date_brand(posts, src_cfg) -> list[tuple[dict, datetime.date|None]]` (post + data reconstituită), `raport(azi: datetime.date) -> str` (markdown-ul raportului). CLI: `python tools/gen_sync.py [--azi YYYY-MM-DD]`.

- [ ] **Step 1: Test failing** — `tests/test_sync.py`:

```python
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
```

- [ ] **Step 2: Rulează** → FAIL.

- [ ] **Step 3: Implementare** — `tools/gen_sync.py` (integral):

```python
#!/usr/bin/env python3
"""gen_sync.py — ce postează brandurile, ce ecouri există, ce sloturi-s libere.

Citește calendarele Acid/Civic direct de pe disc (căile din brand.json →
sync_sources). Nu postează nimic: scrie out/sync-report.md, materia primă
pentru sesiunea de scris calendarul personal.

    python tools/gen_sync.py                # fereastra: azi + 14 zile
    python tools/gen_sync.py --azi 2026-08-12
"""
import argparse
import datetime as dt
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import CFG, ROOT, CALENDAR  # noqa: E402
from schedule import program  # noqa: E402
from social_calendar import parse_brand, parse_social  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

FEREASTRA = 14  # zile


def date_brand(posts, src_cfg):
    """[(post, dată|None)] — meta **Data:** are prioritate; altfel
    reconstruim cu program(start, cadence). Fără start → None."""
    start = src_cfg.get("start")
    reconstruite = (program(dt.date.fromisoformat(start), len(posts),
                            src_cfg["cadence"]["weekdays"])
                    if start else [None] * len(posts))
    return [(p, p["data"] or r) for p, r in zip(posts, reconstruite)]


def sloturi_libere(azi, zile, ocupate):
    """Datele Ma/Jo din fereastră care nu-s deja în calendarul personal."""
    libere = []
    for i in range(zile):
        d = azi + dt.timedelta(days=i)
        if d.weekday() in CFG["cadence"]["weekdays"] and d not in ocupate:
            libere.append(d)
    return libere


def raport(azi):
    linii = [f"# Sync report — {azi.isoformat()} (+{FEREASTRA} zile)", ""]

    ecouri = {}
    if os.path.exists(CALENDAR):
        personal = parse_social(io.open(CALENDAR, encoding="utf-8").read())
        ecouri = {p["ecou"]: p["id"] for p in personal if p.get("ecou")}

    for nume, src in CFG["sync_sources"].items():
        cale = os.path.normpath(os.path.join(ROOT, src["calendar"]))
        linii.append(f"## {nume} — {src['calendar']}")
        if not os.path.exists(cale):
            linii += ["", "⚠ calendarul nu e accesibil pe disc", ""]
            continue
        if not src.get("start"):
            linii.append("⚠ `start` necompletat în brand.json → datele "
                         "posturilor fără meta **Data:** sunt necunoscute")
        linii.append("")
        posts = parse_brand(io.open(cale, encoding="utf-8").read())
        for p, data in date_brand(posts, src):
            if data and not (azi <= data <= azi + dt.timedelta(FEREASTRA)):
                continue
            cheie = f"{nume}:{p['id']}"
            ecou = (f"ecou: {ecouri[cheie]}" if cheie in ecouri
                    else "FĂRĂ ECOU")
            cand = data.isoformat() if data else "dată necunoscută"
            linii.append(f"- `{cheie}` {cand} · {p['pillar'] or '?'} · "
                         f"{p['title'][:60]} · {ecou}")
        linii.append("")

    linii.append("## Sloturi personale libere (Ma/Jo)")
    linii.append("")
    for d in sloturi_libere(azi, FEREASTRA, set()):
        zile_ro = ["Luni", "Marți", "Miercuri", "Joi", "Vineri",
                   "Sâmbătă", "Duminică"]
        linii.append(f"- {d.isoformat()} ({zile_ro[d.weekday()]})")
    linii.append("")
    linii.append("Unghiuri de ecou: reacția ta de fondator la postul de "
                 "brand — ce nu încape în vocea firmei (îndoieli, culise, "
                 "lecția personală). Nu repeta copy-ul.")
    return "\n".join(linii)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--azi", help="data de referință YYYY-MM-DD (implicit azi)")
    a = ap.parse_args()
    azi = dt.date.fromisoformat(a.azi) if a.azi else dt.date.today()

    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    cale = os.path.join(ROOT, "out", "sync-report.md")
    text = raport(azi)
    io.open(cale, "w", encoding="utf-8", newline="\n").write(text + "\n")
    print(text)
    print(f"\nscris: {cale}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Rulează** `python -m pytest tests/test_sync.py -v` → PASS. Apoi smoke real: `python tools/gen_sync.py --azi 2026-08-12` — trebuie să listeze posturi din ambele calendare-frate (cu avertisment `start` necompletat).
- [ ] **Step 5: Commit** `git add -A && git commit -m "feat: gen_sync — raport calendare brand + sloturi libere"`

---

### Task 9: GitHub repo + Pages + base_url real

**Files:**
- Modify: `brand.json` (base_url), `images/social/` (imagine de verificare)

- [ ] **Step 1: Repo + push**

```powershell
git branch -M main
gh repo create sava-alexandru-socials --public --source . --push
```

Dacă `gh` nu e autentificat: oprește-te și cere utilizatorului să ruleze `! gh auth login`.

- [ ] **Step 2: Activează Pages** (branch main, root):

```powershell
$owner = gh api user -q .login
gh api -X POST "repos/$owner/sava-alexandru-socials/pages" -f "source[branch]=main" -f "source[path]=/"
```

- [ ] **Step 3: base_url real** — în `brand.json` înlocuiește `PLACEHOLDER` cu `$owner`. Rulează `python -m pytest tests/ -v` → PASS (nimic nu depinde de placeholder, dar suita confirmă că JSON-ul e valid).

- [ ] **Step 4: Verificare end-to-end hosting** — pune o imagine reală și confirmă că Pages o servește:

```powershell
python -c "from PIL import Image; Image.new('RGB',(64,64),(232,161,60)).save('images/social/_ping.jpg')"
git add -A && git commit -m "chore: base_url real + imagine de verificare Pages" && git push
```

Apoi (Pages are nevoie de ~1-2 min la primul deploy; reîncearcă, nu abandona la primul 404):

```powershell
curl.exe -sI "https://$owner.github.io/sava-alexandru-socials/images/social/_ping.jpg"
```

Expected: `HTTP/2 200` și `content-type: image/jpeg`. La final șterge `_ping.jpg` și commit.

---

### Task 10: Calendarul inițial (4 săptămâni, 8 posturi) + pipeline end-to-end

**Files:**
- Create: `calendar/calendar-social.md`
- Needs from user: 2–4 fotografii în `assets/foto/` (parfumuri, portret) — pilonii `Personal`/`Parfum` nu trec validarea fără ele.

- [ ] **Step 1: Completează `sync_sources.*.start`** în `brand.json` — întreabă utilizatorul care e data primului post al fiecărui brand (sau las-o `null` și raportul avertizează). Rulează `python tools/gen_sync.py` și folosește raportul ca materie primă.

- [ ] **Step 2: Draftează calendarul** — 8 posturi / 4 săptămâni, mix ~40% Ecou / ~30% Proiect+Educativ / ~30% Personal+Parfum, în formatul din Task 3. Primul post, scris integral (ancora de ton — restul se scriu la același nivel, persoana întâi, zero corporate):

````markdown
# SĂPTĂMÂNA 1

## 📌 Post 1 — De ce construiesc două firme deodată
**Imagine:** — · **Pilon:** Educativ

**Facebook**
```
Toată lumea îmi spune că e o greșeală să construiesc două firme deodată. Poate au dreptate.

Acid Studios trăiește din clienți — site-uri, sisteme, muncă plătită acum. CivicPulse trăiește din convingere — un produs pentru administrații, plătit poate la anul.

Una finanțează cealaltă. Una mă învață disciplină, cealaltă răbdare.

Nu recomand nimănui modelul ăsta. Dar nici nu l-aș schimba.
```
**Instagram**
```
Toată lumea îmi spune că e o greșeală să construiesc două firme deodată. Poate au dreptate.

Una trăiește din clienți, cealaltă din convingere. Una finanțează cealaltă.

Nu recomand modelul. Dar nici nu l-aș schimba.

#antreprenoriat #iasi #startup
```
````

Regulile de scris (aplicate de lint, dar și editorial): posturile `Ecou` primesc meta `**Ecou:** acid:wNpN`/`civic:wNpN` și spun ce NU încape în vocea firmei; copy FB fără hashtag; IG max 5; max 2 emoji; prima frază = hook (devine titlul graficii).

- [ ] **Step 3: Validare** — `python tools/gen_social.py --list`. Iterează pe erori de lint până la zero.

- [ ] **Step 4: Pipeline complet**

```powershell
python tools/gen_social.py
python tools/gen_publer.py --start 2026-08-18
```

Expected: 16 PNG-uri în `out/social/`, 16 JPG-uri în `images/social/`, 2 CSV-uri, ledger scris cu 8 intrări `exported`. Deschide 2–3 PNG-uri — verificare vizuală.

- [ ] **Step 5: Utilizatorul revizuiește calendarul + graficile.** Abia după OK: `git add -A && git commit -m "feat: calendar initial 4 saptamani" && git push`.

---

### Task 11: README runbook + checklist Faza 0

**Files:**
- Create: `README.md`

- [ ] **Step 1: Scrie README.md** (integral):

````markdown
# sava-alexandru-socials

Postări programatice pentru paginile personale (FB + IG), în estetica S_A.
Spec: `docs/superpowers/specs/2026-08-11-personal-socials-design.md`.

## Setup o singură dată (manual, în afara codului)

- [ ] Instagram `sava.alexandrul` → Settings → Account type → **Creator** (gratuit, păstrezi tot).
- [ ] Cont Publer → conectează Instagram (auto-publish).
- [ ] În Publer, încearcă să conectezi profilul personal de Facebook.
      Dacă Publer nu acceptă profiluri FB → posturile FB se publică manual
      (copy din calendar, imaginea din `images/social/`); CSV-ul FB rămâne
      sursa de adevăr pentru CE și CÂND.
- [ ] `pip install -r requirements.txt`

## Ciclul de lucru (la 2–4 săptămâni)

```
python tools/gen_sync.py            # 1. ce postează brandurile, ce sloturi am
# 2. scrii/completezi calendar/calendar-social.md (posturile noi)
python tools/gen_social.py          # 3. grafica (lint-ul rulează automat)
python tools/gen_publer.py --start YYYY-MM-DD   # 4. JPG + CSV + ledger
git push                            # 5. Pages publică imaginile (~1 min)
# 6. Publer → Bulk → importă publer-instagram.csv și publer-facebook.csv
python tools/mark_posted.py w1p1 w1p2 ...       # 7. după publicare
```

## Reguli de conținut (aplicate de lint)

Zero hashtag pe FB, max 5 pe IG · max 2 emoji · fără prețuri, partide,
hype, claim-uri CivicPulse inexistente · ecou ≠ repost · fără propoziții
duplicate între posturi.

## Important

Repo-ul e PUBLIC (GitHub Pages) — nimic ne-publicabil aici.
`state/posted.json` = istoricul publicării; nu-l edita de mână,
folosește `mark_posted.py`.
````

- [ ] **Step 2: Commit + push** `git add README.md && git commit -m "docs: runbook + checklist setup" && git push`

- [ ] **Step 3: Predă utilizatorului checklist-ul Faza 0** (conversia IG, conectarea Publer) — sunt acțiuni pe conturile lui, nu ale agentului.

---

## Self-review (făcut la scriere)

- **Acoperire spec:** §2→T11+T7(reminder config); §3→T1,T9; §4→T1; §5→T3,T10; §6→T6; §7→T7; §8→T5,T7; §9→T8; §10→T4; §11→T1–T8 (teste per task); §12 Faza 0→T11; §13 respectat (fără story/LinkedIn/dashboard). `gen-brand-kit` = spec §12 Faza 7 opțională — deliberat NEinclusă în plan; se planifică separat dacă se cere.
- **Tipuri consistente:** `program(start, n, weekdays)` folosit identic în T2/T7/T8; ledger API T5 = apelurile din T7; `parse_brand` T3 = consumul din T4/T8; cheia `ecou` peste tot str|None.
- **Placeholder scan:** singurul „PLACEHOLDER" e valoarea din brand.json înlocuită explicit în T9 Step 3.
