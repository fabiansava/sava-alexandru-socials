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


def test_propozitii_punctuatie_nu_intra_in_dedup():
    """Regression: fragment lung în brut (>=25 caractere) dar scurt după
    normalizare (\\W+ colapsat) nu trebuie să intre în setul de dedup —
    pragul de 25 caractere se aplică formei normalizate, nu celei brute."""
    fraza = "a" + "," * 24 + "z."
    posts = [_post("w1p1", fb=fraza, ig="Primul câmp secundar, diferit de rest."),
             _post("w1p2", fb=fraza, ig="Al doilea câmp secundar, diferit de rest.")]
    assert validate_social(posts) == []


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
