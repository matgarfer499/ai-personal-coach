"""Lidl: the product sitemap, then each in-store product page (docs/plan-supermarkets.md).

robots.txt (checked 2026-12-07) allows the sitemaps and /p/ product pages; it disallows search,
offset, sort and id query strings, which are never used. A page's schema.org Product block gives
the name, brand and EAN, and its data layer the category. Both also carry prices: those fields
are never read. Values come from Open Food Facts by EAN.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date

from coach.supermarkets import CHAIN_SITE, Cached, clip
from coach.supermarkets.web import SourceError

NAME = "Lidl"
REGION = "es"
OFF_STORE = "lidl"
SITEMAP_URL = "https://www.lidl.es/static/sitemap.xml"
LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")
PRODUCT_SITEMAP = re.compile(r"https://www\.lidl\.es/p/export/ES/es/[a-z0-9_]+\.xml\.gz")
# convention: in-store products have 8-digit ids; 9-digit ids starting 100 are the online shop's
# non-food range (3 of 3 sampled on 2026-12-07), which a supermarket receipt never holds.
PRODUCT = re.compile(r"https://www\.lidl\.es/p/[a-z0-9]+(?:-[a-z0-9]+)*/p([0-9]{8})")
# convention: seconds between two product pages: one page at a time, like a person browsing.
PAGE_INTERVAL_S = 1.5
# convention: the data layer's categoryPrimary for food and drink (the other values seen on
# 2026-12-07 were non-food: plants "P+F", household and online-shop paths).
FOOD_CATEGORIES = ("Food",)
# convention: the largest product page read (seen on 2026-12-07: about 0.4 MB) and the most
# product pages one sync reads (916 that day): a hostile or broken site cannot stall the sync.
PAGE_MAX_BYTES = 2_000_000
MAX_PAGES = 5000
JSON_LD = "application/ld+json"
LAYER = re.compile(r"unified_datalayer_product\s*=\s*(?=\{)")
EAN = re.compile(r"[0-9]{8,14}")


def site_rows(client, today: date, brands: list[str]) -> list[Cached]:
    index = client.get(SITEMAP_URL)
    if index is None:
        raise SourceError(f"{SITEMAP_URL} is gone (HTTP 404)")
    maps = [
        u for u in LOC.findall(index.decode("utf-8", "replace")) if PRODUCT_SITEMAP.fullmatch(u)
    ]
    if not maps:
        raise SourceError(f"{SITEMAP_URL} names no product sitemap: the site may have changed")
    urls: dict[str, str] = {}
    for sitemap in maps:
        body = client.get(sitemap) or b""
        for loc in LOC.findall(body.decode("utf-8", "replace")):
            found = PRODUCT.fullmatch(loc)
            if found:
                urls.setdefault(found.group(1), loc)
    if len(urls) > MAX_PAGES:
        raise SourceError(f"{len(urls)} product pages listed, over {MAX_PAGES}: site changed?")
    rows = []
    for done, (number, url) in enumerate(urls.items(), 1):
        page = client.get(url, wait=PAGE_INTERVAL_S, max_bytes=PAGE_MAX_BYTES)
        row = _row(page, number, url, today) if page else None
        if row is not None:
            rows.append(row)
        if done % 100 == 0:
            print(f"{NAME}: {done}/{len(urls)} product pages", file=sys.stderr, flush=True)
    if not rows:
        raise SourceError(
            f"{SITEMAP_URL} led to no readable product page: the site may have changed"
        )
    return rows


def _row(page: bytes, number: str, url: str, today: date) -> Cached | None:
    html = page.decode("utf-8", "replace")
    product = next((p for p in _ld_blocks(html) if p.get("@type") == "Product"), None)
    if product is None:
        return None
    name, brand = _text(product.get("name")), product.get("brand")
    if not name:
        return None
    gtins = product.get("gtin13")
    gtin = gtins[0] if isinstance(gtins, list) and gtins else gtins
    ean = str(gtin) if isinstance(gtin, (str, int)) and EAN.fullmatch(str(gtin)) else ""
    layer = _layer(html)
    primary = _text(layer.get("categoryPrimary"))
    path = _text(layer.get("wonCategoryPrimary"))
    return Cached(
        key=f"web:{number}",
        chain=NAME,
        product_name=name,
        brand=_text(brand.get("name")) if isinstance(brand, dict) else _text(brand),
        category=path.rsplit("/", 1)[-1] if path else primary,
        food=("yes" if primary in FOOD_CATEGORIES else "no") if primary else "",
        ean=ean,
        source=CHAIN_SITE,
        url=url,
        checked_on=today,
    )


def _ld_blocks(html: str):
    """Each JSON-LD script's object, found with str.find (linear: no regex backtracking)."""
    at = html.find("<script")
    while at >= 0:
        start = html.find(">", at)
        end = html.find("</script>", start)
        if start < 0 or end < 0:
            return
        if JSON_LD in html[at:start]:
            yield _json(html[start + 1 : end])
        at = html.find("<script", end)


def _layer(html: str) -> dict:
    """The data layer's JSON object (`unified_datalayer_product = {...}`), or {}."""
    found = LAYER.search(html)
    if found is None:
        return {}
    try:
        value, _ = json.JSONDecoder().raw_decode(html, found.end())
    except (ValueError, RecursionError):
        return {}
    return value if isinstance(value, dict) else {}


def _json(text: str) -> dict:
    try:
        value = json.loads(text)
    except (ValueError, RecursionError):
        return {}
    return value if isinstance(value, dict) else {}


def _text(value) -> str:
    if not isinstance(value, str):
        return ""
    return clip(" ".join("".join(c if c.isprintable() else " " for c in value).split()))
