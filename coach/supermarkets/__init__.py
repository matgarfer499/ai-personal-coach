"""Chain product catalogues cached in the data directory: DATA/supermarkets/<chain>.csv.

What each chain allows and why each source was chosen: docs/plan-supermarkets.md. A row's
`source` says where the product comes from (`chain site` or Open Food Facts) and its
`nutrition_source` where its values come from (blank when it has none). Chain rows are joined to
Open Food Facts by EAN only, never by name. No prices are read or stored. The cache is the
client's private copy: it lives in the data directory, never in the repo.
"""

from __future__ import annotations

import csv
import math
import os
import re
import sys
import tempfile
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

from coach.foods import NUMBERS, PER_UNITS, ROOT
from coach.text import fold

CHAIN_SITE = "chain site"
# convention: the longest text field kept from a source (real ones are under 200 characters);
# longer text is cut, at the source and again on save, so a hostile entry cannot make the CSV
# unreadable.
MAX_TEXT = 500
# convention: a product whose name starts with one of these is not food (cleaning, hygiene,
# household): marks rows the chain gives no category for, such as Mercadona's own list.
NON_FOOD_WORDS = frozenset(
    "detergente suavizante lejia lavavajillas friegasuelos limpiador limpiahogar quitagrasas "
    "champu acondicionador gel desodorante colonia perfume laca espuma panales toallitas "
    "compresas tampones salvaslip papel servilletas panuelos jabon ambientador insecticida "
    "estropajo bayeta fregona pilas dentifrico cepillo maquinilla cuchillas bastoncillos "
    "algodon mascarilla serum maquillaje pintalabios esmalte tinte vela bolsas film "
    "arena".split()
)
DIR = "supermarkets"
FIELDS = [
    "key",
    "chain",
    "product_name",
    "brand",
    "category",
    "food",
    "ean",
    "pack_size",
    "pack_unit",
    "per",
    *NUMBERS,
    "allergens",
    "source",
    "nutrition_source",
    "url",
    "checked_on",
]


@dataclass(frozen=True)
class Cached:
    key: str  # web:<the chain's id> or off:<EAN>
    chain: str
    product_name: str
    brand: str = ""
    category: str = ""
    food: str = ""  # yes, no, or blank when unknown
    ean: str = ""
    pack_size: float | None = None  # one pack, in pack_unit
    pack_unit: str = ""  # g or ml
    per: str = ""  # the basis of the values: "100 g", "100 ml" or blank
    kcal: float | None = None
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None
    fibre_g: float | None = None
    allergens: tuple[str, ...] = ()
    source: str = CHAIN_SITE
    nutrition_source: str = ""
    url: str = ""
    checked_on: date | None = None

    @property
    def has_values(self) -> bool:
        return self.per in PER_UNITS and self.kcal is not None

    @classmethod
    def from_row(cls, row: dict) -> Cached:
        def number(name: str) -> float | None:
            text = (row.get(name) or "").strip()
            value = float(text) if text else None
            if value is not None and not (math.isfinite(value) and value >= 0):
                raise ValueError(f"{row.get('key')}: {name} must be a number, 0 or more")
            return value

        return cls(
            key=row["key"],
            chain=row["chain"],
            product_name=row["product_name"],
            brand=row["brand"],
            category=row["category"],
            food=row["food"],
            ean=row["ean"],
            pack_size=number("pack_size") or None,
            pack_unit=row["pack_unit"],
            per=row["per"],
            **{n: number(n) for n in NUMBERS},
            allergens=tuple(a for a in row["allergens"].split(";") if a),
            source=row["source"],
            nutrition_source=row["nutrition_source"],
            url=row["url"],
            checked_on=date.fromisoformat(row["checked_on"]) if row["checked_on"] else None,
        )

    def to_row(self) -> dict:
        def number(value: float | None) -> str:
            return "" if value is None else f"{value:g}"

        return {
            "key": self.key,
            "chain": self.chain,
            "product_name": clip(self.product_name),
            "brand": clip(self.brand),
            "category": clip(self.category),
            "food": self.food,
            "ean": self.ean,
            "pack_size": number(self.pack_size),
            "pack_unit": self.pack_unit,
            "per": self.per,
            **{n: number(getattr(self, n)) for n in NUMBERS},
            "allergens": clip(";".join(self.allergens)),
            "source": self.source,
            "nutrition_source": self.nutrition_source,
            "url": clip(self.url),
            "checked_on": self.checked_on.isoformat() if self.checked_on else "",
        }


def chain_key(chain: str) -> str:
    """The chain's file name: folded, letters and digits only ("Mercadona" -> mercadona)."""
    key = re.sub(r"[^a-z0-9]+", "-", fold(chain)).strip("-")
    if not key:
        raise ValueError(f"not a chain name: {chain!r}")
    return key


def path(data_dir: Path, chain: str) -> Path:
    return Path(data_dir) / DIR / f"{chain_key(chain)}.csv"


def load(data_dir: Path, chain: str) -> list[Cached]:
    file = path(data_dir, chain)
    if not file.exists():
        return []
    try:
        with file.open(newline="", encoding="utf-8-sig") as handle:
            return [Cached.from_row(r) for r in csv.DictReader(handle)]
    except (csv.Error, KeyError, AttributeError) as err:  # a short row's fields are None
        raise ValueError(
            f"{file.name} cannot be read ({err}): run `coach supermarkets sync` again"
        ) from None


def clip(text: str) -> str:
    return text[:MAX_TEXT]


def cached_chains(data_dir: Path) -> list[str]:
    """The chain keys with a cache file, sorted."""
    folder = Path(data_dir) / DIR
    return sorted(p.stem for p in folder.glob("*.csv")) if folder.is_dir() else []


def load_chains(data_dir: Path, chains: list[str] | None = None) -> list[Cached]:
    """The cached rows of the chains named (all cached chains when none is)."""
    keys = [chain_key(c) for c in chains] if chains else cached_chains(data_dir)
    missing = [k for k in keys if not path(data_dir, k).exists()]
    if missing:
        raise ValueError(
            f"no cached catalogue for {', '.join(missing)}: run `coach supermarkets sync "
            f"{' '.join(missing)}` first"
        )
    return [row for key in dict.fromkeys(keys) for row in load(data_dir, key)]


def save(rows: list[Cached], data_dir: Path, chain: str) -> None:
    """Write the whole file to a temporary file, then replace: a failed write keeps the old one."""
    file = path(data_dir, chain)
    file.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        "w", newline="", encoding="utf-8", dir=file.parent, suffix=".tmp", delete=False
    )
    try:
        with handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(r.to_row() for r in rows)
        os.replace(handle.name, file)
    except BaseException:
        Path(handle.name).unlink(missing_ok=True)
        raise


def _summary(data_dir: Path, key: str) -> dict:
    rows = load(data_dir, key)
    dates = [r.checked_on for r in rows if r.checked_on]
    return {
        "chain": rows[0].chain if rows else key,
        "file": path(data_dir, key).relative_to(data_dir).as_posix(),
        "products": len(rows),
        "with_values": sum(r.has_values for r in rows),
        "checked_on": max(dates).isoformat() if dates else None,
    }


def status(data_dir: Path) -> list[dict]:
    return [_summary(data_dir, key) for key in cached_chains(data_dir)]


def sources() -> dict:
    """Chain key -> source module. A new chain is one module here."""
    from coach.supermarkets import lidl, mercadona

    return {"mercadona": mercadona, "lidl": lidl}


def chain_info(name: str, region: str, root: Path = ROOT) -> dict:
    """The chain's entry in regions/<region>/region.yaml (own and non-food brands)."""
    from coach.regions import load_region

    for chain in load_region(region, root)["chains"]:
        if fold(chain["name"]) == fold(name):
            return chain
    raise ValueError(f"{name} is not in regions/{region}/region.yaml")


def sync(chain: str, data_dir: Path, today: date, client=None, root: Path = ROOT) -> dict:
    """Download the chain's range and its Open Food Facts values; replace its cache file."""
    from coach import off
    from coach.supermarkets import offstore, web

    known = sources()
    module = known.get(chain_key(chain))
    if module is None:
        raise ValueError(f"no source for {chain!r}: known chains are {', '.join(known)}")
    off.user_agent()  # no contact email: stop before the chain crawl, not after it
    client = client or web.Client()
    info = chain_info(module.NAME, module.REGION, root)
    non_food = [fold(b) for b in info.get("non_food_brands") or []]
    own = info.get("own_brands") or []
    site = module.site_rows(client, today, brands=[*own, *(info.get("non_food_brands") or [])])
    site = [replace(r, food="no") if _not_food(r, non_food) else r for r in site]
    pulled = offstore.pull(client, module.NAME, module.OFF_STORE, today)
    by_ean = {r.ean: r for r in pulled}
    joined = []
    for row in site:
        values = by_ean.pop(row.ean, None) if row.ean else None
        if values is None and row.ean and row.food != "no":
            values = offstore.read(client, module.NAME, row.ean, today)
        joined.append(_with_values(row, values) if values else row)
    _progress(f"{module.NAME}: {len(site)} chain rows, {len(pulled)} Open Food Facts rows")
    save([*joined, *by_ean.values()], data_dir, module.NAME)
    return _summary(data_dir, chain_key(module.NAME))


def _not_food(row: Cached, non_food_brands: list[str]) -> bool:
    if fold(row.brand) in non_food_brands:
        return True
    first = re.findall(r"[a-z]+", fold(row.product_name))[:1]
    return row.food == "" and bool(first) and first[0] in NON_FOOD_WORDS


def _with_values(row: Cached, values: Cached) -> Cached:
    """The chain's product with Open Food Facts' values (joined by EAN)."""
    return replace(
        row,
        brand=row.brand or values.brand,
        category=row.category or values.category,
        food=row.food or values.food,
        pack_size=values.pack_size,
        pack_unit=values.pack_unit,
        per=values.per,
        **{n: getattr(values, n) for n in NUMBERS},
        allergens=values.allergens,
        nutrition_source=values.nutrition_source,
    )


def _progress(text: str) -> None:
    print(text, file=sys.stderr, flush=True)
