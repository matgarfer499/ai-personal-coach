"""The chain catalogue cache, its polite HTTP client, the chain sources and the sync.

Every answer is invented and served by a fake opener: no test reaches the network."""

import gzip
import io
import json
import urllib.error
import urllib.parse
from datetime import date

import pytest

from coach import off, supermarkets
from coach.supermarkets import CHAIN_SITE, Cached, lidl, mercadona, offstore, web

DAY = date(2026, 12, 1)
OFF = "Open Food Facts (unverified)"


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeWeb:
    """Answers by URL prefix; records each request's URL and User-Agent."""

    def __init__(self, answers):
        self.answers = answers  # [(prefix, bytes | int status | list of them)]
        self.seen = []

    def __call__(self, request, timeout):
        url = request.full_url
        self.seen.append((url, request.get_header("User-agent")))
        for prefix, answer in self.answers:
            if url.startswith(prefix):
                if isinstance(answer, list):
                    answer = answer.pop(0) if len(answer) > 1 else answer[0]
                if isinstance(answer, int):
                    raise urllib.error.HTTPError(url, answer, "status", {}, io.BytesIO(b""))
                return Response(answer)
        raise AssertionError(f"unexpected request {url}")


def client(fake, slept=None):
    slept = [] if slept is None else slept
    return web.Client(opener=fake, sleep=slept.append, clock=lambda: 0.0)


@pytest.fixture(autouse=True)
def contact(monkeypatch):
    monkeypatch.setenv(off.CONTACT_ENV, "tester@example.org")


# --- cache -------------------------------------------------------------------------------------


def test_cache_rows_round_trip_and_keep_missing_values_blank(tmp_path):
    rows = [
        Cached(key="web:1", chain="Mercadona", product_name="Pan de prueba", checked_on=DAY),
        Cached(
            key="off:8400000000011",
            chain="Mercadona",
            product_name="Leche de prueba",
            brand="Marca",
            ean="8400000000011",
            food="yes",
            pack_size=1000.0,
            pack_unit="ml",
            per="100 ml",
            kcal=46.0,
            protein_g=3.1,
            carbs_g=4.7,
            fat_g=1.6,
            allergens=("en:milk",),
            source=OFF,
            nutrition_source=OFF,
            checked_on=DAY,
        ),
    ]
    supermarkets.save(rows, tmp_path, "Mercadona")
    assert (tmp_path / "supermarkets" / "mercadona.csv").exists()
    assert supermarkets.load(tmp_path, "mercadona") == rows
    assert rows[0].fibre_g is None and not rows[0].has_values and rows[1].has_values


def test_a_failed_save_keeps_the_previous_cache(tmp_path):
    good = [Cached(key="web:1", chain="Lidl", product_name="Pan", checked_on=DAY)]
    supermarkets.save(good, tmp_path, "Lidl")

    class Broken:
        def to_row(self):
            raise RuntimeError("disk full")

    with pytest.raises(RuntimeError):
        supermarkets.save([*good, Broken()], tmp_path, "Lidl")
    assert supermarkets.load(tmp_path, "Lidl") == good
    assert [p.name for p in (tmp_path / "supermarkets").iterdir()] == ["lidl.csv"]


def test_status_counts_rows_values_and_the_check_date(tmp_path):
    supermarkets.save(
        [
            Cached(key="web:1", chain="Lidl", product_name="Pan", checked_on=DAY),
            Cached(
                key="off:4000000000017",
                chain="Lidl",
                product_name="Yogur",
                per="100 g",
                kcal=60.0,
                source=OFF,
                nutrition_source=OFF,
                checked_on=DAY,
            ),
        ],
        tmp_path,
        "Lidl",
    )
    assert supermarkets.status(tmp_path) == [
        {
            "chain": "Lidl",
            "file": "supermarkets/lidl.csv",
            "products": 2,
            "with_values": 1,
            "checked_on": "2026-12-01",
        }
    ]


# --- web client --------------------------------------------------------------------------------


def test_chain_sites_get_no_contact_and_open_food_facts_gets_it():
    fake = FakeWeb([("https://", b"ok")])
    http = client(fake)
    http.get("https://www.lidl.es/static/sitemap.xml")
    http.get("https://world.openfoodfacts.org/api/v2/search?x=1", off=True)
    (_, chain_agent), (_, off_agent) = fake.seen
    assert "@" not in chain_agent and chain_agent.startswith("ai-personal-coach/")
    assert off_agent == off.user_agent()


def test_requests_to_one_host_are_spaced():
    now = [0.0]
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        now[0] += seconds

    http = web.Client(opener=FakeWeb([("https://", b"ok")]), sleep=sleep, clock=lambda: now[0])
    for _ in range(3):
        http.get("https://www.lidl.es/p/a/p11000001", wait=1.5)
    http.get("https://tienda.mercadona.es/sitemap.xml", wait=1.5)  # another host: no wait
    assert slept == [1.5, 1.5]


def test_not_found_is_none_blocked_stops_and_busy_retries():
    http = client(FakeWeb([("https://a.example/404", 404), ("https://a.example/403", 403)]))
    assert http.get("https://a.example/404") is None
    with pytest.raises(web.SourceError, match="403"):
        http.get("https://a.example/403")
    slept = []
    busy = client(FakeWeb([("https://b.example/", [503, 503, b"done"])]), slept)
    assert busy.get("https://b.example/x") == b"done"
    assert slept == list(web.RETRY_WAITS_S)
    with pytest.raises(web.SourceError, match="busy"):
        client(FakeWeb([("https://c.example/", 503)])).get("https://c.example/x")


def test_answers_over_the_size_cap_are_refused(monkeypatch):
    monkeypatch.setattr(web, "MAX_BYTES", 10)
    http = client(FakeWeb([("https://a.example/big", b"x" * 11), ("https://a.example/gz", None)]))
    with pytest.raises(web.SourceError, match="too large"):
        http.get("https://a.example/big")
    bomb = client(FakeWeb([("https://a.example/gz", gzip.compress(b"y" * 50))]))
    with pytest.raises(web.SourceError, match="too large"):
        bomb.get("https://a.example/gz.xml.gz")


# --- sources -----------------------------------------------------------------------------------

MERCADONA_SITEMAP = b"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://tienda.mercadona.es</loc></url>
  <url><loc>https://tienda.mercadona.es/product/101/pan-prueba-hacendado-paquete</loc></url>
  <url><loc>https://tienda.mercadona.es/product/102/gel-prueba-deliplus-bote</loc></url>
  <url><loc>https://tienda.mercadona.es/product/104/detergente-ropa-marca-botella</loc></url>
  <url><loc>https://elsewhere.example/product/103/no-es-de-la-tienda</loc></url>
</urlset>"""


def test_mercadona_rows_come_from_the_sitemap_only():
    fake = FakeWeb([(mercadona.SITEMAP_URL, MERCADONA_SITEMAP)])
    rows = mercadona.site_rows(client(fake), DAY, brands=["Hacendado", "Deliplus"])
    assert [(r.key, r.product_name, r.brand) for r in rows] == [
        ("web:101", "Pan prueba hacendado paquete", "Hacendado"),
        ("web:102", "Gel prueba deliplus bote", "Deliplus"),
        ("web:104", "Detergente ropa marca botella", ""),
    ]
    assert rows[0].url == "https://tienda.mercadona.es/product/101/pan-prueba-hacendado-paquete"
    assert rows[0].source == CHAIN_SITE and rows[0].ean == "" and not rows[0].has_values
    assert [url for url, _ in fake.seen] == [mercadona.SITEMAP_URL]


LIDL_INDEX = b"""<sitemapindex><sitemap>
<loc>https://www.lidl.es/p/export/ES/es/product_sitemap.xml.gz</loc>
</sitemap><sitemap><loc>https://www.lidl.es/s/es-ES/tiendas/sitemap.xml</loc></sitemap>
</sitemapindex>"""
LIDL_PRODUCTS = gzip.compress(
    b"""<urlset>
<url><loc>https://www.lidl.es/p/marca-yogur-de-prueba/p11000001</loc></url>
<url><loc>https://www.lidl.es/p/marca-maceta-de-prueba/p11000002</loc></url>
<url><loc>https://www.lidl.es/p/marca-tostadora-online/p100000003</loc></url>
<url><loc>https://www.lidl.es/p/marca-sin-pagina/p11000004</loc></url>
</urlset>"""
)


def lidl_page(name, brand, ean, category):
    product = {
        "@context": "http://schema.org",
        "@type": "Product",
        "sku": "1",
        "gtin13": [ean],
        "name": name,
        "url": "https://www.lidl.es/p/x/p1",
        "brand": {"@type": "Brand", "name": brand},
        "offers": [{"@type": "Offer", "price": "1.49", "priceCurrency": "EUR"}],
    }
    layer = {"categoryPrimary": category, "price": 1.49, "wonCategoryPrimary": "Mundos/Lacteos"}
    return (
        f'<html><script type="application/ld+json">{json.dumps(product)}</script>'
        f"<script>var unified_datalayer_product = {json.dumps(layer)}</script></html>"
    ).encode()


def test_lidl_rows_come_from_in_store_product_pages_without_prices():
    fake = FakeWeb(
        [
            (lidl.SITEMAP_URL, LIDL_INDEX),
            ("https://www.lidl.es/p/export/", LIDL_PRODUCTS),
            (
                "https://www.lidl.es/p/marca-yogur",
                lidl_page("Yogur de prueba", "MARCA", "4000000000017", "Food"),
            ),
            (
                "https://www.lidl.es/p/marca-maceta",
                lidl_page("Maceta", "MARCA", "4000000000024", "P+F"),
            ),
            ("https://www.lidl.es/p/marca-sin-pagina", 404),
        ]
    )
    rows = lidl.site_rows(client(fake), DAY, brands=[])
    assert [(r.key, r.product_name, r.brand, r.ean, r.food) for r in rows] == [
        ("web:11000001", "Yogur de prueba", "MARCA", "4000000000017", "yes"),
        ("web:11000002", "Maceta", "MARCA", "4000000000024", "no"),
    ]
    assert rows[0].url == "https://www.lidl.es/p/marca-yogur-de-prueba/p11000001"
    assert "1.49" not in json.dumps([r.to_row() for r in rows])
    assert not any("p100000003" in url for url, _ in fake.seen)  # online shop: not the store


def off_hit(code, name, brand="Marca", quantity=500, unit="g", stores="Mercadona"):
    return {
        "code": code,
        "product_name": name,
        "brands": brand,
        "stores": stores,
        "product_quantity": quantity,
        "product_quantity_unit": unit,
        "nutrition_data_per": "100g",
        "categories_tags": ["en:dairies", "en:yogurts"],
        "allergens_tags": ["en:milk"],
        "nutriments": {
            "energy-kcal_100g": 60,
            "proteins_100g": 4,
            "carbohydrates_100g": 5,
            "fat_100g": 2.5,
        },
    }


def page(count, *hits, pages=None):
    return json.dumps(
        {"count": count, "page_count": pages if pages is not None else 1, "hits": list(hits)}
    ).encode()


def test_open_food_facts_pull_pages_by_store_in_spain_and_drops_duplicates(monkeypatch):
    monkeypatch.setattr(offstore, "PAGE_SIZE", 2)
    fake = FakeWeb(
        [
            (
                off.SEARCH_URL,
                [
                    page(
                        4,
                        off_hit("8400000000011", "Yogur A"),
                        off_hit("8400000000028", "Yogur B"),
                        pages=2,
                    ),
                    page(
                        4,
                        off_hit("8400000000035", "Yogur C"),
                        off_hit("8400000000011", "Yogur A"),
                        pages=2,
                    ),
                ],
            ),
        ]
    )
    rows = offstore.pull(client(fake), "Mercadona", "mercadona", DAY)
    assert [r.ean for r in rows] == ["8400000000011", "8400000000028", "8400000000035"]
    first = rows[0]
    assert (first.key, first.source, first.nutrition_source) == ("off:8400000000011", OFF, OFF)
    assert (first.per, first.kcal, first.pack_size, first.pack_unit) == ("100 g", 60, 500, "g")
    assert (first.category, first.food, first.allergens) == ("yogurts", "yes", ("en:milk",))
    assert len(fake.seen) == 2 and all("tester@example.org" in agent for _, agent in fake.seen)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(fake.seen[0][0]).query)
    assert query["q"] == ['stores:"mercadona" countries:"en:spain"']
    assert query["page"] == ["1"] and query["sort_by"] == ["code"]


# --- sync --------------------------------------------------------------------------------------


def test_sync_joins_by_ean_only_fills_from_open_food_facts_and_marks_non_food(tmp_path):
    fake = FakeWeb(
        [
            (lidl.SITEMAP_URL, LIDL_INDEX),
            ("https://www.lidl.es/p/export/", LIDL_PRODUCTS),
            (
                "https://www.lidl.es/p/marca-yogur",
                lidl_page("Yogur de prueba", "Milbona", "4000000000017", "Food"),
            ),
            (
                "https://www.lidl.es/p/marca-maceta",
                lidl_page("Maceta", "W5", "4000000000024", "Food"),
            ),
            ("https://www.lidl.es/p/marca-sin-pagina", 404),
            # No product tagged with the store: the yogurt is filled by its EAN.
            (off.SEARCH_URL, page(0, pages=0)),
            (
                "https://world.openfoodfacts.org/api/v3/product/4000000000017",
                json.dumps(
                    {
                        "status": "success",
                        "code": "4000000000017",
                        "product": off_hit("4000000000017", "Yogur OFF"),
                    }
                ).encode(),
            ),
        ]
    )
    summary = supermarkets.sync("lidl", tmp_path, DAY, client=client(fake))
    rows = supermarkets.load(tmp_path, "Lidl")
    yogurt, pot = rows
    # The chain's name and URL stay; values come from OFF and say so.
    assert (yogurt.product_name, yogurt.source, yogurt.nutrition_source) == (
        "Yogur de prueba",
        CHAIN_SITE,
        OFF,
    )
    assert (yogurt.kcal, yogurt.pack_size, yogurt.url) == (
        60,
        500,
        "https://www.lidl.es/p/marca-yogur-de-prueba/p11000001",
    )
    # A non-food own brand (region.yaml non_food_brands) is never looked up in OFF.
    assert pot.food == "no" and not pot.has_values
    assert not any("4000000000024" in url for url, _ in fake.seen)
    assert summary == {
        "chain": "Lidl",
        "file": "supermarkets/lidl.csv",
        "products": 2,
        "with_values": 1,
        "checked_on": "2026-12-01",
    }


def test_sync_refuses_an_unknown_chain(tmp_path):
    with pytest.raises(ValueError, match="mercadona, lidl"):
        supermarkets.sync("Carrefour", tmp_path, DAY, client=client(FakeWeb([])))


def test_lidl_without_product_pages_stops_instead_of_emptying_the_cache():
    empty = gzip.compress(b"<urlset></urlset>")
    fake = FakeWeb([(lidl.SITEMAP_URL, LIDL_INDEX), ("https://www.lidl.es/p/export/", empty)])
    with pytest.raises(web.SourceError):
        lidl.site_rows(client(fake), DAY, brands=[])
    no_product = b"<html>no product block</html>"
    fake = FakeWeb(
        [
            (lidl.SITEMAP_URL, LIDL_INDEX),
            ("https://www.lidl.es/p/export/", LIDL_PRODUCTS),
            ("https://www.lidl.es/p/", no_product),
        ]
    )
    with pytest.raises(web.SourceError):
        lidl.site_rows(client(fake), DAY, brands=[])


def test_sync_asks_for_the_contact_email_before_any_request(tmp_path, monkeypatch):
    monkeypatch.delenv(off.CONTACT_ENV)
    fake = FakeWeb([])
    with pytest.raises(ValueError, match=off.CONTACT_ENV):
        supermarkets.sync("lidl", tmp_path, DAY, client=client(fake))
    assert fake.seen == []


def test_an_open_food_facts_row_without_values_gives_no_nutrition_source():
    site = Cached(key="web:1", chain="Lidl", product_name="Pan", ean="4000000000017")
    bare = Cached(key="off:4000000000017", chain="Lidl", product_name="Pan", source=OFF)
    assert supermarkets._with_values(site, bare).nutrition_source == ""


def test_a_corrupt_gzip_answer_is_a_source_error():
    broken = gzip.compress(b"x" * 100)[:10] + b"\xff" * 20
    fake = FakeWeb([("https://www.lidl.es/p/export/", broken)])
    with pytest.raises(web.SourceError):
        client(fake).get("https://www.lidl.es/p/export/ES/es/product_sitemap.xml.gz")


def test_the_cache_takes_the_basis_from_the_label_never_from_the_pack_unit():
    hit = off_hit("8400000000059", "Bebida", quantity=1000, unit="ml")
    del hit["nutrition_data_per"]
    row = offstore.to_cached(hit, "Mercadona", DAY)
    assert (row.per, row.pack_size, row.nutrition_source, row.has_values) == ("", None, "", False)


def test_a_cut_answer_is_a_source_error():
    import http.client

    def cut(request, timeout):
        raise http.client.IncompleteRead(b"half")

    with pytest.raises(web.SourceError, match="could not read"):
        web.Client(opener=cut, sleep=lambda s: None, clock=lambda: 0.0).get("https://a.example/")


def test_sync_marks_unknown_rows_whose_first_word_is_never_food(tmp_path):
    fake = FakeWeb([(mercadona.SITEMAP_URL, MERCADONA_SITEMAP), (off.SEARCH_URL, page(0, pages=0))])
    supermarkets.sync("mercadona", tmp_path, DAY, client=client(fake))
    food = {r.key: r.food for r in supermarkets.load(tmp_path, "mercadona")}
    assert food == {"web:101": "", "web:102": "no", "web:104": "no"}


def test_a_dropped_connection_is_a_source_error():
    def reset(request, timeout):
        raise ConnectionResetError("reset by peer")

    with pytest.raises(web.SourceError, match="could not reach"):
        web.Client(opener=reset, sleep=lambda s: None, clock=lambda: 0.0).get("https://a.example/")


def test_an_unknown_chain_is_refused_before_asking_for_the_contact(tmp_path, monkeypatch):
    monkeypatch.delenv(off.CONTACT_ENV)
    with pytest.raises(ValueError, match="mercadona, lidl"):
        supermarkets.sync("Carrefour", tmp_path, DAY, client=client(FakeWeb([])))


# --- hostile sources (security review) ---------------------------------------------------------


def test_redirects_to_another_host_or_to_http_are_refused():
    import urllib.request

    handler = web._SameHostRedirects()
    request = urllib.request.Request(
        "https://world.openfoodfacts.org/x", headers={"User-Agent": "a"}
    )
    for target in ("https://evil.example/x", "http://world.openfoodfacts.org/x"):
        assert handler.redirect_request(request, None, 302, "Found", {}, target) is None
    same = handler.redirect_request(
        request, None, 302, "Found", {}, "https://world.openfoodfacts.org/y"
    )
    assert same is not None and same.full_url == "https://world.openfoodfacts.org/y"


def test_lidl_pages_are_read_without_regex_backtracking_and_with_a_size_cap():
    hostile = (
        b'<script type="application/ld+json">' * 20000 + b"unified_datalayer_product = {" * 20000
    )
    assert lidl._row(hostile, "11000009", "https://www.lidl.es/p/x/p11000009", DAY) is None
    assert lidl.PAGE_MAX_BYTES < web.MAX_BYTES


def test_long_text_is_clipped_and_an_unreadable_cache_is_a_clear_error(tmp_path):
    hit = off_hit("8400000000011", "x" * 200_000)
    row = offstore.to_cached(hit, "Mercadona", DAY)
    assert len(row.product_name) == supermarkets.MAX_TEXT
    file = supermarkets.path(tmp_path, "Mercadona")
    file.parent.mkdir(parents=True)
    file.write_text("key,chain\n" + "a," + "y" * 200_000 + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="mercadona.csv"):
        supermarkets.load(tmp_path, "Mercadona")


def test_deep_json_and_odd_field_types_are_skipped_not_crashes():
    deep = "[" * 100_000 + "]" * 100_000
    assert lidl._json(deep) == {}
    with pytest.raises(web.SourceError):
        offstore._json(deep.encode(), "https://world.openfoodfacts.org/x")
    hit = off_hit("8400000000011", "Yogur") | {"nutrition_data_per": ["100g"]}
    assert offstore.to_cached(hit, "Mercadona", DAY).per == ""


def test_lidl_finds_the_product_and_data_layer_past_earlier_mentions():
    page = lidl_page("Yogur", "MARCA", "4000000000017", "Food").replace(
        b"<html>",
        b'<html><link rel="alternate" type="application/ld+json" href="/x.json">'
        b"<script>if (window.unified_datalayer_product) { track(); }</script>",
    )
    row = lidl._row(page, "11000001", "https://www.lidl.es/p/x/p11000001", DAY)
    assert (row.product_name, row.food) == ("Yogur", "yes")


def test_odd_off_container_types_are_skipped_not_crashes():
    for field, value in (("nutriments", [1]), ("allergens_tags", 5), ("categories_tags", 5)):
        row = offstore.to_cached(off_hit("8400000000011", "Yogur") | {field: value}, "M", DAY)
        assert row.product_name == "Yogur", field


def test_every_long_text_field_is_clipped_on_save_and_a_short_row_is_a_clear_error(tmp_path):
    long = "x" * 200_000
    rows = [Cached(key="web:1", chain="Mercadona", product_name=long, url=long, allergens=(long,))]
    supermarkets.save(rows, tmp_path, "Mercadona")
    (saved,) = supermarkets.load(tmp_path, "Mercadona")
    assert len(saved.product_name) == len(saved.url) == supermarkets.MAX_TEXT
    file = supermarkets.path(tmp_path, "Mercadona")
    file.write_text(",".join(supermarkets.FIELDS) + "\nweb:1,Mercadona\n", encoding="utf-8")
    with pytest.raises(ValueError, match="mercadona.csv"):
        supermarkets.load(tmp_path, "Mercadona")


def test_a_gzip_answer_is_held_to_the_lower_cap():
    fake = FakeWeb([("https://a.example/", gzip.compress(b"x" * 1000))])
    with pytest.raises(web.SourceError, match="too large"):
        client(fake).get("https://a.example/s.xml.gz", max_bytes=100)
