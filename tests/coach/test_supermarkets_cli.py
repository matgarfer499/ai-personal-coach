"""`coach supermarkets ...` and `coach products add --from-cache`, on an invented cache."""

import json
from datetime import date

import pytest

from coach import catalogue, supermarkets
from coach.cli import main
from coach.profile import Profile, save_profile
from coach.supermarkets import CHAIN_SITE, Cached

TODAY = "2026-12-07"
DAY = date(2026, 12, 1)
OFF = "Open Food Facts (unverified)"
GREEK = Cached(
    key="off:8400000000028",
    chain="Mercadona",
    product_name="Yogur griego natural",
    brand="Hacendado",
    food="yes",
    ean="8400000000028",
    pack_size=500.0,
    pack_unit="g",
    per="100 g",
    kcal=120.0,
    protein_g=4.0,
    carbs_g=4.5,
    fat_g=9.5,
    allergens=("en:milk",),
    source=OFF,
    nutrition_source=OFF,
    url="https://world.openfoodfacts.org/product/8400000000028",
    checked_on=DAY,
)
SITE_ONLY = Cached(
    key="web:77",
    chain="Mercadona",
    product_name="Pan rustico hacendado paquete",
    brand="Hacendado",
    source=CHAIN_SITE,
    url="https://tienda.mercadona.es/product/77/pan-rustico-hacendado-paquete",
    checked_on=DAY,
)
LIDL_MILK = Cached(
    key="web:11000001",
    chain="Lidl",
    product_name="Leche semidesnatada",
    brand="Milbona",
    food="yes",
    ean="4000000000017",
    pack_size=1000.0,
    pack_unit="ml",
    per="100 ml",
    kcal=46.0,
    protein_g=3.1,
    carbs_g=4.7,
    fat_g=1.6,
    fibre_g=0.0,
    source=CHAIN_SITE,
    nutrition_source=OFF,
    url="https://www.lidl.es/p/milbona-leche-semidesnatada/p11000001",
    checked_on=DAY,
)


@pytest.fixture
def data_dir(tmp_path):
    save_profile(
        Profile(
            sex="female",
            birth_date=date(1992, 3, 10),
            height_cm=165,
            weight_kg=62,
            goal="maintenance",
            activity_level="desk",
            language="es",
            region="es",
            screening={"scoff_positive": False},
        ),
        tmp_path / "profile.yaml",
    )
    supermarkets.save([GREEK, SITE_ONLY], tmp_path, "Mercadona")
    supermarkets.save([LIDL_MILK], tmp_path, "Lidl")
    return tmp_path


def run(capsys, data_dir, *args):
    code = main(["--data-dir", str(data_dir), "--today", TODAY, *args, "--json"])
    return code, json.loads(capsys.readouterr().out)


def test_status_lists_each_cached_chain(capsys, data_dir):
    code, out = run(capsys, data_dir, "supermarkets", "status")
    assert code == 0
    assert [(c["chain"], c["products"], c["with_values"]) for c in out["chains"]] == [
        ("Lidl", 1, 1),
        ("Mercadona", 2, 1),
    ]
    assert "sync" in out["note"]


def test_search_finds_cached_products_in_the_chains_named(capsys, data_dir):
    code, out = run(capsys, data_dir, "supermarkets", "search", "yogur", "griego")
    assert code == 0 and [h["key"] for h in out["hits"]] == ["off:8400000000028"]
    code, out = run(capsys, data_dir, "supermarkets", "search", "yogur", "--chain", "Lidl")
    assert code == 0 and out["hits"] == []


def test_match_reads_receipt_lines_against_the_clients_chains(capsys, data_dir):
    code, out = run(capsys, data_dir, "tastes", "set", "chains", "Lidl")
    assert code == 0
    code, out = run(
        capsys, data_dir, "supermarkets", "match", "2 LECHE SEMI 1,15", "YOG GRIEGO", "TOTAL 9,99"
    )
    assert code == 0 and out["chains"] == ["Lidl"]
    milk, greek, total = out["lines"]
    assert (milk["status"], milk["quantity"], milk["candidates"][0]["key"]) == (
        "matched",
        2,
        "web:11000001",
    )
    assert greek["status"] == "no_match" and greek["ask"]  # Mercadona is not a chain of hers
    assert total["status"] == "non_food" and not total["ask"]
    assert "9,99" not in json.dumps(out, ensure_ascii=False)
    code, out = run(capsys, data_dir, "supermarkets", "match", "YOG GRIEGO", "--chain", "Mercadona")
    assert out["lines"][0]["status"] == "matched"


def test_match_needs_a_cache_for_the_chain(capsys, data_dir):
    code, out = run(capsys, data_dir, "supermarkets", "match", "PAN", "--chain", "Dia")
    assert code == 2 and "sync" in out["message"]


def test_sync_refuses_a_chain_without_a_source(capsys, data_dir):
    code, out = run(capsys, data_dir, "supermarkets", "sync", "Carrefour")
    assert code == 2 and "mercadona, lidl" in out["message"]


def test_a_cached_product_becomes_a_menu_item(capsys, data_dir):
    code, out = run(
        capsys,
        data_dir,
        "products",
        "add",
        "8400000000028",
        "--chain",
        "Mercadona",
        "--from-cache",
    )
    assert code == 0, out
    added = out["added"]
    assert (added["product_name"], added["chain"], added["per"]) == (
        "Yogur griego natural",
        "Mercadona",
        "100 g",
    )
    assert (added["kcal"], added["pack_size"], added["allergens"]) == (120, 500, ["en:milk"])
    assert added["source"] == OFF and added["url"].startswith("https://world.openfoodfacts.org/")
    assert added["fetched_on"] == DAY.isoformat()  # when the cache read OFF, not today
    code, out = run(capsys, data_dir, "foods", "search", "yogur", "griego")
    assert [p["barcode"] for p in out["products"]] == ["8400000000028"]
    code, out = run(capsys, data_dir, "menu", "--item", "Yogur griego natural=125")
    assert code == 0 and out["kcal"] == 150


def test_from_cache_needs_values_an_ean_and_no_label(capsys, data_dir):
    code, out = run(
        capsys, data_dir, "products", "add", "8400000000099", "--chain", "Mercadona", "--from-cache"
    )
    assert code == 2 and "not in the Mercadona cache" in out["message"]
    supermarkets.save(
        [
            SITE_ONLY,
            Cached(
                key="off:8400000000042",
                chain="Mercadona",
                product_name="Sin datos",
                ean="8400000000042",
                source=OFF,
                checked_on=DAY,
            ),
        ],
        data_dir,
        "Mercadona",
    )
    code, out = run(
        capsys, data_dir, "products", "add", "8400000000042", "--chain", "Mercadona", "--from-cache"
    )
    assert code == 2 and "--label" in out["message"]
    code, out = run(
        capsys, data_dir, "products", "add", "--label", "--from-cache", "--chain", "Mercadona"
    )
    assert code == 2 and "--from-cache" in out["message"]
    assert catalogue.load(data_dir) == []
