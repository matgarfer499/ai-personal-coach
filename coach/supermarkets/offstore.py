"""Open Food Facts rows for one chain: the products tagged with its store, sold in Spain.

Checked live on 2026-12-07: Search-a-licious (`off.SEARCH_URL`) filters with
`stores:"mercadona" countries:"en:spain"` (7165 products; 1094 for Lidl), sorts by `code` and
gives at most 100 a page. The API v2 search answered 503 to a paged pull even at 7 s spacing,
and Search-a-licious has no brand tag field, so the store tag is the filter. OFF allows 10
searches and 15 product reads a minute per IP. Each product goes through `off._product`, so its
checks (values above 100 g or 900 kcal per 100 g are missing, the label basis wins) are the same
as for `coach products add`. Everything OFF returns is unverified, crowd-sourced data.
"""

from __future__ import annotations

import json
import re
import urllib.parse
from datetime import date

from coach import off
from coach.catalogue import SOURCE
from coach.supermarkets import Cached, clip
from coach.supermarkets.web import SourceError
from coach.text import fold

# convention: OFF's own page limit.
PAGE_SIZE = 100
# convention: Search-a-licious pages through at most this many hits (Elasticsearch's window).
MAX_HITS = 10_000
# convention: seconds between OFF searches and between product reads: OFF's 10 searches and 15
# reads a minute, with a margin (503s were seen at 7 s spacing on 2026-12-07; then we wait and
# retry, web.RETRY_WAITS_S).
SEARCH_INTERVAL_S = 7
READ_INTERVAL_S = 4.5
COUNTRY = "en:spain"  # the chains' country (regions/es); the only region with chain sources
FIELDS = (
    "code",
    "product_name",
    "product_name_es",
    "brands",
    "product_quantity",
    "product_quantity_unit",
    "nutrition_data_per",
    "categories_tags",
    "allergens_tags",
    "nutriments",
)


def _tag(text: str) -> str:
    """OFF's tag form of a store name ("Mercadona" -> mercadona)."""
    return re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")


def to_cached(raw: dict, chain: str, today: date) -> Cached | None:
    """A Cached row from one OFF product; None without a name or a valid barcode."""
    product = off._product(raw)
    if not product["name"] or not off.BARCODE.fullmatch(product["barcode"]):
        return None
    # The label's basis only: a pack unit (ml for a drink labelled per 100 g) is not one, and
    # `products add --from-cache` trusts this field.
    basis = raw.get("nutrition_data_per")
    if not isinstance(basis, str) or off.BASES.get(basis) is None:
        product |= {"per": None, "pack_size": None}
    tags = raw.get("categories_tags")
    categories = [c for c in tags if isinstance(c, str)] if isinstance(tags, list) else []
    category = off._text(categories[-1].split(":", 1)[-1].replace("-", " ")) if categories else ""
    unit = {"100 g": "g", "100 ml": "ml"}.get(product["per"] or "", "")
    return Cached(
        key=f"off:{product['barcode']}",
        chain=chain,
        product_name=clip(product["name"]),
        brand=clip(product["brand"] or ""),
        category=clip(category or ""),
        food="yes",
        ean=product["barcode"],
        pack_size=product["pack_size"],
        pack_unit=unit if product["pack_size"] else "",
        per=product["per"] or "",
        **product["values"],
        allergens=tuple(product["allergens"]),
        source=SOURCE,
        nutrition_source=SOURCE if product["per"] else "",
        url=product["url"],
        checked_on=today,
    )


def _json(body: bytes | None, url: str) -> dict:
    try:
        answer = json.loads(body or b"{}")
    except (ValueError, RecursionError):
        raise SourceError(f"Open Food Facts answered something that is not JSON: {url}") from None
    if not isinstance(answer, dict):
        raise SourceError(f"Open Food Facts answered an unexpected shape: {url}")
    return answer


def pull(client, chain: str, store: str, today: date) -> list[Cached]:
    """Every product OFF tags with the store in Spain; one row per EAN."""
    rows: dict[str, Cached] = {}
    page = 1
    while True:
        query = urllib.parse.urlencode(
            {
                "q": f'stores:"{_tag(store)}" countries:"{COUNTRY}"',
                "langs": "es,en",
                "page_size": PAGE_SIZE,
                "page": page,
                "sort_by": "code",
                "fields": ",".join(FIELDS),
            }
        )
        url = f"{off.SEARCH_URL}?{query}"
        answer = _json(client.get(url, wait=SEARCH_INTERVAL_S, off=True), url)
        if answer.get("errors"):
            raise SourceError(f"Open Food Facts refused the search: {answer['errors']!r:.200}")
        hits = [h for h in answer.get("hits") or [] if isinstance(h, dict)]
        for hit in hits:
            row = to_cached(hit, chain, today)
            if row is not None:
                rows.setdefault(row.ean, row)
        pages = answer.get("page_count")
        last = min(pages, MAX_HITS // PAGE_SIZE) if isinstance(pages, int) else page
        if not hits or page >= last:
            return list(rows.values())
        page += 1


def read(client, chain: str, ean: str, today: date) -> Cached | None:
    """One product by EAN (API v3, no `fields`: see off.product), or None when OFF lacks it."""
    if not off.BARCODE.fullmatch(ean):
        return None
    url = off.PRODUCT_URL.format(barcode=ean)
    answer = _json(client.get(url, wait=READ_INTERVAL_S, off=True), url)
    product = answer.get("product")
    if answer.get("status") == "failure" or not isinstance(product, dict):
        return None
    return to_cached(product | {"code": answer.get("code", ean)}, chain, today)
