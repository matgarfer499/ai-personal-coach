# Plan: Mercadona and Lidl product catalogues, receipt matching, chain shopping lists

Research done on 2026-12-07 with plain HTTP requests (user agent `ai-personal-coach/research`, no
contact, postal code, name or email) and web searches. Nothing fetched here is committed: the
cache lives in the data directory only.

## What each source turned out to be

### Mercadona (tienda.mercadona.es)

- `robots.txt` allows only `/`, `/favicon.ico`, `/sitemap.xml` and `/product`, and disallows
  `/api` and `/legal`. The shop's product data (EAN, pack size, category, label photos) is only
  in the `/api` JSON, so the coach never calls it, whatever it would answer.
- `/sitemap.xml` (one request, about 1 MB) lists every product page of the online shop: 4457
  URLs of the form `/product/<id>/<slug>` on 2026-12-07, each with `lastmod` of the day. The slug
  is the product name with brand and pack ("batido-chocolate-hacendado-pack-6").
- A product page is a script shell: its HTML carries only a `<title>` with the display name. It
  adds nothing the slug lacks except accents, so the pages are not fetched (4457 requests for
  accents is not polite).
- Terms of use: not read. `tienda.mercadona.es/legal` is disallowed by `robots.txt`, and
  `info.mercadona.es` answers 403 to automated reads; a web search found no copy. The cache is
  therefore built only from what `robots.txt` allows (the sitemap), kept private in the data
  directory, never redistributed.
- **Chosen source:** the sitemap for the current range (name, pack words, product URL, id), plus
  Open Food Facts filtered by the chain for EAN, brand, pack size, category and nutrition.

### Lidl (www.lidl.es)

- `robots.txt` disallows search, offset, sort and id query strings, `/user-api/` and `/cqe/`;
  product pages (`/p/<slug>/p<id>`) and the sitemaps are allowed.
- `/static/sitemap.xml` points to `/p/export/ES/es/product_sitemap.xml.gz` (about 130 KB, 7738
  product URLs on 2026-12-07). Ids of 9 digits starting `100` are the online shop (non-food:
  three sampled pages were a kettle, a projector and a toy); 916 ids of 8 digits are the in-store
  range (food, drinks, plants, some household), which is what a receipt holds.
- A product page holds a schema.org `Product` JSON-LD block (`name`, `brand`, `gtin13` EAN,
  `url`, `sku`) and a `unified_datalayer_product` object with `categoryPrimary` ("Food" for
  food) and a category path. Nutrition is only an image of the label (no text), and the pack size
  is not on the page. Both blocks also carry price fields; the coach never reads them.
- Terms (aviso legal, checked 2026-12-07): reproduction, distribution and public communication
  of the site's contents for commercial purposes without Lidl's authorisation are forbidden. No
  clause on automated reading was found there or in "Información legal". A private,
  non-commercial cache in the client's data directory fits; it is never committed or shared.
- **Chosen source:** the product sitemap, then each 8-digit product page (one at a time, paced),
  for name, brand, EAN and category; nutrition and pack size from Open Food Facts by that EAN.

### Open Food Facts (OFF)

- Counts on 2026-12-07 (API v2 search, `countries_tags=en:spain`): 6826 products with store tag
  `mercadona`, 1095 with `lidl`, 499 Milbona; 10968 Hacendado products worldwide. Store tags also
  hold products no longer sold, so OFF is not the range; it is the nutrition.
- A v2 search page holds at most 100 products. A Lidl test page had nutrition basis on 100 of
  100, kcal on 99 and pack quantity on 88.
- Limits: 10 searches and 15 product reads a minute per IP; over them OFF answers 503 (seen
  twice at 7 s spacing during this research). OFF needs a contact email in the user agent
  (`COACH_OFF_CONTACT`, as in `coach/off.py`).
- During the first real sync the v2 search kept answering 503 to a paged pull even after waits of
  30 and 60 s. Search-a-licious (the search `coach/off.py` already uses) filters with
  `stores:"mercadona" countries:"en:spain"` (7165 products; 1094 for Lidl), sorts by `code`,
  returns `nutrition_data_per` and answered in about 0.2 s, so the pull uses it. It has no brand
  tag field, so own-brand products not tagged with the store are not pulled.

## Design

### Cache: `DATA/supermarkets/<chain>.csv`

One file per chain (`mercadona.csv`, `lidl.csv`), gitignored with the rest of `data/`. Columns:
`key, chain, product_name, brand, category, food, ean, pack_size, pack_unit, per, kcal,
protein_g, carbs_g, fat_g, fibre_g, allergens, source, nutrition_source, url, checked_on`.

- `source` says where the row's product comes from: `chain site` (sitemap or product page) or
  `Open Food Facts (unverified)`. `nutrition_source` says where the values come from: blank (no
  values) or `Open Food Facts (unverified)`. A Lidl row with OFF nutrition says both honestly.
- Chain rows are joined to OFF rows **by EAN only**, never by name: a Mercadona sitemap row has no
  EAN, so it stays name and URL with no values, and the OFF rows for that chain sit beside it.
- `food` is `yes`, `no` or blank (unknown): Lidl's `categoryPrimary`, OFF rows are food, and a row
  whose brand is in the chain's `non_food_brands` (`regions/es/region.yaml`) is `no`.
- `key` is `web:<chain id>` or `off:<EAN>`. No prices anywhere.
- A sync writes a temporary file and replaces the old one only when the run finished: a failed
  run keeps the previous cache.

### Sources: one module per chain

`coach/supermarkets/` holds the cache (`__init__.py`), polite HTTP (`web.py`), the OFF pull
(`offstore.py`), the matcher (`match.py`) and one module per chain (`mercadona.py`, `lidl.py`). A
chain module gives its display name, its site rows and its OFF store tag (own and non-food brands
come from `region.yaml`); adding a chain is one new module plus a line in the registry.

- HTTP: chain sites get `ai-personal-coach/<version>` with **no contact** (the email is for OFF
  only, a deliberate difference from `off.user_agent()`, which OFF requests still use); timeouts;
  a minimum interval per host; a size cap per answer (and after gunzip); 404 skips the page; 403
  and 429 stop the sync with a clear error; OFF's 503 waits and retries a bounded number of times.
- Only `<loc>` URLs on the chain's own host and product path are followed. XML is read with a
  regular expression for `<loc>`, never an entity-expanding parser.

### Receipt matching: `coach supermarkets match LINE... [--chain C]`

The model reads the receipt photo and passes each line as text; the CLI only matches.

- A line is parsed into a leading count (`2 LECHE...`), a weight (`0,456 kg`) and words; trailing
  money amounts are dropped and never echoed.
- Words are folded (case, accents), split at punctuation and at letter-digit boundaries
  (`TRIGO50%` is `trigo 50`). A receipt word matches a product word exactly (singular or plural),
  as a prefix (`Q` is queso, `DESN` desnatado), or as an abbreviation that keeps the first letter
  and the order of letters (`PCHG` pechuga). One-letter words count for less. Product words left
  unmatched lower the score a little, so the plainest product wins; numbers that appear in both
  add a little.
- Candidates whose names are the same apart from brand and pack words are one product (the
  sitemap row and its OFF row); the representative is the one with values.
- Each line gets `status`: `matched` (best score at least the match threshold and clear of the
  next product by the ambiguity margin), `ambiguous` (two products within the margin), `no_match`
  (nothing reaches the threshold) or `non_food` (receipt furniture such as TOTAL or IVA, or the
  best product is non-food). `ask` is true for `ambiguous` and `no_match`. Each line returns its
  quantity, weight and the best candidates with score, pack size and unit, EAN, source and
  whether it has values.

### Using a matched product in menus

`coach products add EAN --chain CHAIN --from-cache` promotes a cached row into
`data/catalogue.csv` through the same checks as an OFF add (name clash, `--per`, `--pack-size`,
`--replaces`), with the cache's values, pack size and OFF allergens, and the OFF page as the URL
(its attribution). From there it works as every catalogue product does: `coach foods search`,
`coach menu --item`, the shopping list. The cache itself is never added to the menu table: its
thousands of near-identical names would break the unique-name rule.

### Shopping list by chain

`coach shopping` and the PDF already put catalogue products under their chain with `packs`. Two
changes: chains are listed in the client's `tastes.chains` order, and chain names are compared
folded, so "mercadona" and "Mercadona" are one group. A generic food is never swapped for a cached
product on its own: the client picks the product (receipt or `/menu` step 5), and `--replaces`
puts it on the generic food's line. Generic foods with no product stay under "any" as today.

### Thermomix

Recipe sources get the tag `thermomix`; /menu prefers sources with it when `thermomix` is in the
client's `equipment`. Each source is fetched before it is listed.

### Constants (all `# convention:`, listed in `docs/conventions.md`)

Match threshold and ambiguity margin, short-word weight, extra-word penalty, number bonus, the
receipt furniture words, pack words, per-host intervals (chain pages, OFF searches, OFF reads),
OFF retry waits, size caps, the Lidl in-store id pattern.

## Out of scope

Prices, store locations, Carrefour, Dia and other chains, changes to energy, macros or safety.
Mercadona label photos and the `/api` JSON stay unused. Non-food third-party products at Mercadona
(no category in the sitemap) are `food` unknown, not `no`.
