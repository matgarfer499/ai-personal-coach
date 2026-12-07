"""Mercadona: the online shop's sitemap, one request (docs/plan-supermarkets.md).

robots.txt (checked 2026-12-07) allows /sitemap.xml and /product pages and disallows /api, the
only place with EANs and values, so the shop's API is never called. A product page holds only the
name, which the sitemap's slug already gives, so pages are not fetched either. Values come from
Open Food Facts rows tagged with the store or with Mercadona's own food brands.
"""

from __future__ import annotations

import re
from datetime import date

from coach.supermarkets import CHAIN_SITE, Cached
from coach.supermarkets.web import SourceError
from coach.text import fold

NAME = "Mercadona"
REGION = "es"
OFF_STORE = "mercadona"
SITEMAP_URL = "https://tienda.mercadona.es/sitemap.xml"
LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")
# Only the shop's own product pages, by id and slug.
PRODUCT = re.compile(
    r"https://tienda\.mercadona\.es/product/([0-9]{1,12})/([a-z0-9]+(?:-[a-z0-9]+)*)"
)


def site_rows(client, today: date, brands: list[str]) -> list[Cached]:
    body = client.get(SITEMAP_URL)
    if body is None:
        raise SourceError(f"{SITEMAP_URL} is gone (HTTP 404)")
    text = body.decode("utf-8", errors="replace")
    rows: dict[str, Cached] = {}
    for loc in LOC.findall(text):
        found = PRODUCT.fullmatch(loc)
        if found is None:
            continue
        number, slug = found.groups()
        words = slug.replace("-", " ")
        rows.setdefault(
            number,
            Cached(
                key=f"web:{number}",
                chain=NAME,
                product_name=words[:1].upper() + words[1:],
                brand=_brand(words, brands),
                source=CHAIN_SITE,
                url=loc,
                checked_on=today,
            ),
        )
    if not rows:
        raise SourceError(f"{SITEMAP_URL} lists no product pages: the shop may have changed")
    return list(rows.values())


def _brand(words: str, brands: list[str]) -> str:
    """The first brand of region.yaml whose words appear in the slug, else blank."""
    padded = f" {words} "
    return next((b for b in brands if f" {fold(b)} " in padded), "")
