"""Receipt lines and searches against the cached chain catalogues. Invented products and lines."""

import json
from datetime import date

import pytest

from coach.supermarkets import CHAIN_SITE, Cached, match

DAY = date(2026, 12, 1)
OFF = "Open Food Facts (unverified)"


def row(key, name, brand="", chain="Mercadona", ean="", food="", values=False, **extra):
    numbers = (
        {"per": "100 g", "kcal": 60.0, "protein_g": 10.0, "carbs_g": 3.0, "fat_g": 1.0}
        if values
        else {}
    )
    return Cached(
        key=key,
        chain=chain,
        product_name=name,
        brand=brand,
        ean=ean,
        food="yes" if values and not food else food,
        source=OFF if key.startswith("off:") else CHAIN_SITE,
        nutrition_source=OFF if values else "",
        checked_on=DAY,
        **numbers,
        **extra,
    )


ROWS = [
    row("web:1", "Leche semidesnatada hacendado brick", brand="Hacendado"),
    row("off:8400000000011", "Leche semidesnatada", "Hacendado", ean="8400000000011", values=True),
    row("web:2", "Leche semidesnatada sin lactosa hacendado brick", brand="Hacendado"),
    row("web:3", "Batido de leche sabor cacao hacendado pack 6", brand="Hacendado"),
    row("web:4", "Pechuga de pavo en lonchas finas hacendado paquete", brand="Hacendado"),
    row("web:5", "Pechuga de pollo entera bandeja"),
    row("web:6", "Yogur griego natural hacendado pack 6", brand="Hacendado"),
    row("off:8400000000028", "Yogur griego natural", "Hacendado", ean="8400000000028", values=True),
    row("web:7", "Queso rallado mozzarella hacendado paquete", brand="Hacendado"),
    row("web:8", "Queso rallado emmental hacendado paquete", brand="Hacendado"),
    row("web:9", "Detergente liquido bosque verde botella", brand="Bosque Verde", food="no"),
    row("web:10", "Manzana golden granel"),
    row(
        "web:20",
        "Yogur natural",
        "Milbona",
        chain="Lidl",
        ean="4000000000017",
        values=True,
        pack_size=500.0,
        pack_unit="g",
    ),
]


def one(line, rows=ROWS):
    return match.receipt([line], rows)[0]


def test_an_exact_name_is_matched_and_the_plain_product_wins():
    result = one("LECHE SEMIDESNATADA")
    assert result["status"] == "matched"
    assert result["ask"] is False
    best = result["candidates"][0]
    # The sitemap row and its OFF row are one product; the one with values represents it.
    assert best["product_name"] == "Leche semidesnatada"
    assert best["has_values"] is True and best["ean"] == "8400000000011"
    names = [c["product_name"] for c in result["candidates"]]
    assert "Leche semidesnatada hacendado brick" not in names


def test_abbreviated_words_match_by_prefix_and_by_abbreviation():
    assert one("PECH.PAVO FINAS")["candidates"][0]["key"] == "web:4"
    assert one("PCHG PAVO FIN")["candidates"][0]["key"] == "web:4"
    greek = one("YOG GRIEGO NAT")
    assert greek["status"] == "matched"
    assert greek["candidates"][0]["key"] == "off:8400000000028"


def test_two_products_equally_close_make_the_line_ambiguous():
    result = one("QUESO RALLADO")
    assert result["status"] == "ambiguous"
    assert result["ask"] is True
    assert {c["key"] for c in result["candidates"][:2]} == {"web:7", "web:8"}


def test_receipt_furniture_and_non_food_products_are_flagged_not_asked():
    for line in ("TOTAL 23,45", "BOLSA PLASTICO 0,15", "TARJETA"):
        result = one(line)
        assert result["status"] == "non_food", line
        assert result["ask"] is False
    detergent = one("DETERG. LIQUIDO")
    assert detergent["status"] == "non_food"
    assert detergent["candidates"][0]["key"] == "web:9"


def test_a_line_that_matches_nothing_is_asked():
    result = one("XQZW KLMN")
    assert result["status"] == "no_match"
    assert result["ask"] is True
    assert result["candidates"] == []


def test_quantity_weight_and_prices():
    counted = one("2 YOG GRIEGO NAT 3,10")
    assert counted["quantity"] == 2
    assert counted["candidates"][0]["key"] == "off:8400000000028"
    weighed = one("MANZANA GOLDEN 0,456 kg 1,99 €/kg 0,91")
    assert weighed["quantity"] == 1
    assert weighed["weight_kg"] == 0.456
    assert weighed["candidates"][0]["key"] == "web:10"
    # Money on the line is dropped, never echoed back.
    text = json.dumps(weighed, ensure_ascii=False)
    assert "1,99" not in text and "0,91" not in text and "1.99" not in text


def test_pack_size_and_chain_come_with_each_candidate():
    best = one("YOGUR NATURAL")["candidates"][0]
    assert best["chain"] == "Lidl"
    assert (best["pack_size"], best["pack_unit"]) == (500.0, "g")
    assert best["source"] == CHAIN_SITE and best["nutrition_source"] == OFF
    assert best["score"] <= 1


def test_receipts_are_matched_only_against_the_chains_given():
    lidl = [r for r in ROWS if r.chain == "Lidl"]
    assert one("LECHE SEMIDESNATADA", lidl)["status"] == "no_match"


def test_digits_glued_to_words_are_split_and_count_a_little():
    rows = [
        row("web:30", "Pan integral 50 trigo hacendado paquete"),
        row("web:31", "Pan integral 100 trigo hacendado paquete"),
    ]
    assert one("PAN INTEGRAL TRIGO50%", rows)["candidates"][0]["key"] == "web:30"


@pytest.mark.parametrize("words", [["pavo"], ["pechuga", "pavo"], ["PECH", "pavo"]])
def test_search_finds_products_by_words(words):
    hits = match.search(words, ROWS)
    assert hits[0]["key"] == "web:4"


def test_search_without_words_is_refused():
    with pytest.raises(ValueError):
        match.search(["  ", "%"], ROWS)


def test_a_pack_word_drops_only_the_number_after_it():
    rows = [row("web:40", "Bote garbanzos cocidos"), row("web:41", "Garbanzos cocidos")]
    # Same product apart from the pack word: one candidate, not two.
    assert len(one("GARBANZOS COCIDOS", rows)["candidates"]) == 1


def test_a_non_food_product_as_close_as_a_food_one_is_asked_not_skipped():
    rows = [
        row("web:50", "Crema antiarrugas", brand="Deliplus", food="no"),
        row("web:51", "Crema catalana"),
    ]
    result = one("CREMA", rows)
    assert result["status"] == "ambiguous" and result["ask"] is True


def test_a_receipt_word_first_does_not_hide_a_food_product():
    rows = [*ROWS, row("off:8400000000042", "Base pizza fina", ean="8400000000042", values=True)]
    assert one("BASE PIZZA", rows)["status"] == "matched"
    assert one("BOLSA PLASTICO", rows)["status"] == "non_food"


def test_spanish_plurals_in_es_match_the_singular():
    rows = [row("web:40", "Limón granel"), row("web:41", "Melón piel de sapo")]
    assert one("LIMONES", rows)["candidates"][0]["key"] == "web:40"


def test_two_receipt_words_can_abbreviate_one_product_word():
    rows = [
        row("off:8400000000066", "Leche desnatada", ean="8400000000066", values=True),
        row("off:8400000000073", "Leche semidesnatada", ean="8400000000073", values=True),
    ]
    result = one("LECHE SEMI DESN", rows)
    assert result["status"] == "matched"
    assert result["candidates"][0]["key"] == "off:8400000000073"


def test_one_extra_word_is_enough_to_tell_two_products_apart():
    rows = [
        row("off:8400000000080", "Arroz redondo", ean="8400000000080", values=True),
        row("off:8400000000097", "Arroz redondo vaporizado", ean="8400000000097", values=True),
        row("web:50", "Platano macho pieza"),
    ]
    assert one("ARROZ REDONDO", rows)["status"] == "matched"
    assert one("PLATANO MACHO", rows)["candidates"][0]["key"] == "web:50"  # pieza is a pack word


def test_close_non_food_rivals_make_a_non_food_line_not_an_ambiguous_one():
    rows = [  # as the sync marks them: a non-food brand, a non-food first word
        row("web:60", "Detergente ropa bosque verde botella", "Bosque Verde", food="no"),
        row("web:61", "Detergente ropa marca liquido botella", food="no"),
    ]
    assert one("DETERG. ROPA", rows)["status"] == "non_food"


def test_a_tax_bag_or_discount_line_never_matches_a_food_product():
    rows = [
        *ROWS,
        row("off:8400000000042", "Base pizza fina", ean="8400000000042", values=True),
        row("off:8400000000103", "Canonigos bolsa", ean="8400000000103", values=True),
    ]
    for line in ("BASE 21% 4,13", "BOLSA 0,15", "DESCUENTO LECHE SEMIDESNATADA -0,30"):
        assert one(line, rows)["status"] == "non_food", line


def test_a_better_single_word_match_does_not_swallow_the_next_receipt_word():
    # "MINI PIZZ": "minipizz" is a prefix of the first word, but "mini" matches the second one
    # better; "PIZZ" then matches nothing and must not be credited.
    assert one("MINI PIZZ", [row("web:70", "Minipizzas mini")])["candidates"] == []


def test_a_base_line_matches_a_chain_row_of_unknown_food_status():
    # Mercadona's own rows carry no EAN, so their food status stays unknown (blank).
    assert one("BASE PIZZA", [row("web:80", "Base pizza fina")])["status"] == "matched"
