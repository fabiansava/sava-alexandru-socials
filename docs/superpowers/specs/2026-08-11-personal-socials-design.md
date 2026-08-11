# Spec: Sistem social personal — Sava Alexandru (FB + IG)

**Data:** 2026-08-11 · **Status:** aprobat (arhitectura B, accent chihlimbar, design integral)

## 1. Context și obiectiv

Există două sisteme „publer" funcționale, cu ADN comun (Acid Studios → portat și îmbunătățit în CivicPulse):
calendar Markdown scris de om → grafică PIL → JPG-uri hostate public → CSV bulk import în Publer, manual.
Zero AI runtime, zero API-uri, zero credențiale în pipeline.

Obiectiv: al treilea sistem, pentru paginile personale
(FB profil `profile.php?id=100082889537240`, IG `sava.alexandrul`), care:

- postează despre Acid Studios, CivicPulse, proiecte, persoană, parfumuri — din perspectivă de antreprenor;
- e **sincronizat** cu calendarele celor două branduri (ecou, nu repost);
- e **non-spammy**: 2 posturi/săptămână, offset față de branduri, lint anti-hype;
- are estetică personală proprie, din aceeași familie vizuală (aceleași fonturi).

Arhitectura aleasă: **B — engine parametrizat în repo nou**. Repo-urile Acid/Civic rămân neatinse.
Codul de plecare este cel din `civicpulse.ro/tools/` (versiunea îmbunătățită), generalizat printr-un config unic.

## 2. Constrângeri de platformă (verificate în Faza 0)

1. **FB profil personal**: Meta API nu permite auto-publish pe profiluri. Plan: CSV cu coloana
   `Reminder Column` activă → Publer trimite notificare pe mobil, postare manuală în 2 tap-uri.
   **Risc:** e posibil ca Publer să nu accepte conectarea profilurilor FB deloc (restricții API).
   Faza 0 verifică; fallback: postare complet manuală pe FB (copy gata în calendar, imagine pe telefon),
   IG rămâne automatizat.
2. **IG `sava.alexandrul`**: auto-publish cere cont Professional. Pas manual (utilizator): conversie la
   Creator — gratuită, păstrează handle și followers.
3. **Publer citește doar URL-uri publice** pentru `Media URL` → hosting pe GitHub Pages (§3).

## 3. Repo, hosting, deploy

- Repo: `sava-alexandru-socials` (directorul curent), git + GitHub, **GitHub Pages** activat pe `main`.
- `BAZA_URL` = `https://<github-user>.github.io/sava-alexandru-socials/images/social`
  (username detectat cu `gh api user` la implementare).
- Deploy imagini = `git push`. Zero FTPS, zero secrete.
- **Regulă de conținut:** repo-ul poate deveni public (Pages gratuit cere repo public pe plan free) —
  nimic în repo care nu poate fi public. Copy-ul din calendar devine oricum postare publică.
  Fără date de clienți, fără telefoane, fără strategie sensibilă.

Structură:

```
sava-alexandru-socials/
├── brand.json               # config unic — sursa de adevăr (§4)
├── calendar/
│   └── calendar-social.md   # calendarul personal (§5)
├── assets/foto/             # fotografii personale/parfumuri (input pt. template foto)
├── fonts/                   # Inter 300–600 + SpaceMono 400/700 woff2 (copiate din civicpulse)
├── images/social/           # JPG-uri publicate (committed, servite de Pages)
├── out/social/              # PNG + CSV generate (gitignored)
├── state/posted.json        # ledger publicare (§8)
├── tools/
│   ├── _shared.py
│   ├── social_calendar.py   # parser + lint (portat din civicpulse, citește brand.json)
│   ├── gen-social.py        # grafică PIL: template text / shot / foto (§6)
│   ├── gen-publer.py        # CSV instagram + facebook-reminder, ledger enforced (§7)
│   ├── gen-sync.py          # raport sincronizare cu calendarele brandurilor (§9)
│   ├── mark-posted.py       # actualizează ledger-ul
│   └── gen-brand-kit.py     # avatar S_A + cover FB (fază opțională)
├── tests/
├── docs/superpowers/specs/  # acest document
└── requirements.txt         # Pillow, fontTools, pytest — versiuni pinuite
```

## 4. `brand.json` — config unic

Închide defectul „token-uri triplicate" din sistemele existente. Toate generatoarele îl citesc; zero
constante de brand în cod.

```json
{
  "brand": "Sava Alexandru",
  "wordmark": "S_A",
  "alt_prefix": "Sava Alexandru — ",
  "label": "calendar-personal",
  "base_url": "https://<user>.github.io/sava-alexandru-socials/images/social",
  "palette": {
    "fundal": "#0a0a0c", "text": "#f5f5f0", "muted": "#8a8a85",
    "accent": "#e8a13c", "accent_deep": "#b97a1e"
  },
  "fonts": { "sans": "Inter", "mono": "SpaceMono", "cache_dir": "~/.cache/sava-fonts" },
  "formats": { "ig-portret": [1080, 1350], "patrat": [1080, 1080] },
  "platforms": {
    "instagram": { "format": "ig-portret", "reminder": false, "link_in_comment": false },
    "facebook":  { "format": "patrat",     "reminder": true,  "link_in_comment": true }
  },
  "cadence": { "time": "19:15", "weekdays": [1, 3] },
  "pillars": {
    "Ecou": "text", "Proiect": "shot", "Educativ": "text",
    "Personal": "foto", "Parfum": "foto"
  },
  "sync_sources": {
    "acid":  { "calendar": "../acidstudios.ro/context/strategy/calendar-social.md",
               "cadence": { "time": "18:30", "weekdays": [0, 2, 4] }, "start": null },
    "civic": { "calendar": "../civicpulse.ro/context/strategy/calendar-social.md",
               "cadence": { "time": "08:45", "weekdays": [0, 2, 4] }, "start": null }
  },
  "lint": { "vezi §10": "reguli [eticheta, regex] + limite hashtag/emoji" }
}
```

`sync_sources.*.start` = data primului post al brandului (completată de operator când brandul își
rulează `gen-publer.py --start`); folosită la reconstrucția datelor (§9).

## 5. Calendarul personal

Același format Markdown ca civicpulse (parser identic), cu două diferențe:

- platforme: **Facebook** și **Instagram** (fără LinkedIn);
- meta opțională nouă: `**Ecou:** acid:w2p5` sau `**Ecou:** civic:w3p1` — provenența posturilor-ecou.

```markdown
# SĂPTĂMÂNA 1

## 📌 Post 1 — De ce am pornit CivicPulse
**Imagine:** — · **Pilon:** Ecou · **Ecou:** civic:w1p1

**Facebook**
```
<copy>
```
**Instagram**
```
<copy + max 5 hashtag-uri>
```
```

Mix editorial țintă (peste 4 săptămâni, 8 posturi): Ecou ~40% · Proiect+Educativ ~30% ·
Personal+Parfum ~30%. Mixul e ghid editorial, nu regulă de lint.

Calendarul inițial (4 săptămâni) este draftat de Claude în sesiune, revizuit de utilizator —
fără AI runtime, consistent cu filozofia sistemelor existente.

## 6. Grafică (`gen-social.py`)

Portat din civicpulse: `font()` (merge woff2 latin+latin-ext → TTF, cache), `incadreaza()`, `rupe()`,
`deseneaza_titlu()`, `eticheta()`, `titlu_grafic()` (headline = prima propoziție din copy-ul FB, emoji
eliminate). Paletă/fonturi din `brand.json`.

Trei template-uri (map pilon→template în config):

| Template | Folosit de | Descriere |
|---|---|---|
| `text` | Ecou, Educativ | tipografic: fundal `#0a0a0c`, hairline grid subtil, eticheta pilon uppercase mono chihlimbar, headline Space Mono fitted, wordmark `S_A` (underscore chihlimbar) jos-stânga |
| `shot` | Proiect | panou screenshot cu umbră offset chihlimbar + bordură (adaptat `panou_captura`), ancoră stânga pe layouturi late |
| `foto` | Personal, Parfum | **nou**: fotografie cover-crop full-bleed, gradient întunecat jos, headline peste gradient, eticheta chihlimbar; sursa în `assets/foto/` |

Formate generate: `ig-portret` 1080×1350 și `patrat` 1080×1080. Fără `story` (generat dar neconsumat
și în sistemele existente — YAGNI).

## 7. Publicare (`gen-publer.py`)

Portat din civicpulse (HEADERS 12 coloane, `link_din_text()` cu UTM, export JPG q=86), adaptat:

- 2 CSV-uri: `publer-instagram.csv`, `publer-facebook.csv`;
- FB: `Reminder Column` activă (postare manuală asistată pe profil); IG: auto-publish;
- `Date` din cadență `brand.json` (Ma/Jo 19:15), prima postare pe `--start` indiferent de zi
  (algoritmul `program()` existent); `--dates` pentru override;
- link în primul comentariu doar pe FB; IG link-in-bio;
- UTM: `utm_source={platforma}&utm_medium=social&utm_campaign=personal`; linkurile pot ținti
  `acidstudios.ro` sau `civicpulseai.ro` (regexul de domeniu acceptă ambele + fallback fără link);
- validare `validate_social()` **enforced** — abort la violări (modelul civicpulse);
- `exporta_jpg()` primește lista filtrată (fix pentru defectul acidstudios).

Flux operator (o dată la 2–4 săptămâni):

1. `python tools/gen-social.py`
2. `python tools/gen-publer.py --start YYYY-MM-DD`
3. `git push` (Pages publică JPG-urile)
4. Publer → Bulk → import CSV; FB primește reminders
5. `python tools/mark-posted.py w1p1 w1p2 ...` după publicare

## 8. Ledger de stare (`state/posted.json`)

Închide cel mai mare gap al sistemelor existente (re-emitere accidentală, `--skip N` manual).

```json
{ "w1p1": { "exported": "2026-08-12", "published": { "facebook": "2026-08-12", "instagram": "2026-08-12" } } }
```

- `gen-publer.py` sare automat posturile cu `exported`/`published` în ledger; `--force` le include;
- la scrierea CSV-urilor, posturile emise primesc `exported`;
- `mark-posted.py <id>... [--platform facebook|instagram|all]` setează `published`;
- `--skip` dispare;
- fișierul e committed (istoric publicare = parte din sistem).

## 9. Sincronizare cu brandurile (`gen-sync.py`) — piesa nouă

Citește direct calendarele Acid și Civic de pe disc (căi în `sync_sources`; format identic, parserul
civicpulse le citește pe ambele — regexuri compatibile cu ambele scheme meta).

Reconstrucția datelor de postare ale brandurilor:

- Acid: folosește meta `**Data:**` unde există; altfel `program(start, cadence)` din `sync_sources`;
- Civic: nu are date în calendar → exclusiv `program(start, cadence)`;
- dacă `start` e null → raportul listează posturile fără date, cu avertisment.

Output: `out/sync-report.md` (gitignored), pentru fereastra următoarelor 14 zile:

1. ce postează fiecare brand (id, titlu, pilon, dată estimată);
2. care posturi de brand au deja ecou personal (`**Ecou:**` în calendarul personal, cu ledger status);
3. ce sloturi personale Ma/Jo sunt libere;
4. sugestii de unghi (mecanic: titlul brandului + pilonul → prompt de ecou pentru autor, fără AI).

Raportul e input pentru sesiunea de scris calendar, nu postează nimic.

## 10. Lint anti-spam (în `social_calendar.py`, reguli din `brand.json`)

Portate din civicpulse: fără hype (`revoluționar`, `de ultimă generație`, 🚀 în copy), fără prețuri
publicate, fără acronime de partide (case-sensitive), fără claim-uri de feature-uri inexistente
CivicPulse — concret, regexurile civic pentru: rapoarte PDF, alerte email/SMS, digest, social
listening (copiate în `brand.json`, aplicate tuturor posturilor).

Noi, specifice personal:

- Instagram: max 5 hashtag-uri; Facebook: zero hashtag-uri;
- max 2 emoji per copy;
- fără propoziții duplicate între posturile calendarului personal (set normalizat de propoziții);
- posturile `Ecou`: nicio propoziție identică cu copy-ul postului de brand sursă (ecou = perspectivă,
  nu repost) — comparație pe propoziții normalizate;
- `Ecou` fără meta `**Ecou:**` validă (sursă existentă în calendarul brandului) = violare.

Ambele generatoare abortează la violări (exit 1, listă de erori).

## 11. Testare

Pytest, modelul civicpulse (o regulă lint = un test pozitiv + un test negativ „nu mușcă limbaj normal"):

- teste lint (hashtag, emoji, duplicate, ecou-repost, hype, partide);
- test parser pe calendar fixture (inclusiv meta `Ecou`, imagine `—`);
- test `program()` pentru cadența Ma/Jo cu start în zi arbitrară;
- test ledger: post `exported` e sărit, `--force` îl include;
- test reconstrucție date sync (start + cadență → date corecte).

## 12. Faze de implementare (ordinea de livrare)

- **Faza 0 — feasibility (manual, utilizator + asistat):** conversie IG la Creator; verificare în Publer
  că profilul FB personal se poate conecta (reminder-mode). Rezultatul decide varianta FB (§2).
- **Faza 1 — schelet:** git init, repo GitHub + Pages, `brand.json`, fonturi, structură, requirements pinuit.
- **Faza 2 — engine:** `social_calendar.py` + lint + teste.
- **Faza 3 — grafică:** `gen-social.py` (text, shot, foto) + verificare vizuală pe posturi de probă.
- **Faza 4 — publicare:** `gen-publer.py` + ledger + `mark-posted.py` + teste.
- **Faza 5 — sync:** `gen-sync.py` + raport.
- **Faza 6 — conținut:** calendar inițial 4 săptămâni (8 posturi) draftat în sesiune + fotografii
  furnizate de utilizator în `assets/foto/`.
- **Faza 7 (opțional):** `gen-brand-kit.py` — avatar monogram S_A + cover FB.

## 13. Scope out (YAGNI)

Format story · LinkedIn personal · dashboard de tracking · domeniu personal · orice API Meta/Publer ·
AI runtime în pipeline · modificări în repo-urile acidstudios.ro / civicpulse.ro.

## 14. Riscuri

| Risc | Mitigare |
|---|---|
| Publer nu acceptă profil FB personal | Faza 0 verifică; fallback postare manuală FB, IG rămâne automat |
| GitHub Pages cere repo public pe plan free | regulă de conținut §3 — nimic ne-publicabil în repo |
| Publer schimbă template-ul CSV | `HEADERS` singurul punct de editare (moștenit din sistemele existente) |
| Calendarele brand își schimbă formatul | parserul e copiat, nu partajat — sync-ul degradează cu avertisment, nu blochează pipeline-ul personal |
| `start` necompletat în `sync_sources` | raport fără date + avertisment explicit |
