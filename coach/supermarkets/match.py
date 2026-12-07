"""Match receipt lines (and search words) to cached chain products.

The model reads the receipt photo and passes its lines as text; this only matches. A receipt word
matches a product word exactly (singular or plural), as a prefix ("Q" queso, "DESN" desnatado),
or as an abbreviation keeping the first letter and the letters' order ("PCHG" pechuga); two
receipt words may abbreviate one product word ("SEMI DESN" semidesnatada). Money on
a line is dropped and never echoed. Thresholds and word lists are conventions
(docs/conventions.md), not knowledge rules: a match is a suggestion the client confirms.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from coach.supermarkets import Cached
from coach.text import fold

# convention: the least score (0 to 1) for a product to be a candidate.
MATCH_MIN = 0.6
# convention: two different products whose scores are closer than this make a line ambiguous.
AMBIGUOUS_MARGIN = 0.05
# convention: candidates shown per receipt line.
CANDIDATES = 3
# convention: search hits shown by default.
SEARCH_LIMIT = 10
# convention: how much a receipt word counts, by length: 1 letter a third, 2 letters two thirds,
# 3 or more in full (a single letter is weak evidence).
FULL_WORD_LETTERS = 3
# convention: scores for a word that is equal, a prefix (long, or of 1-2 letters), or an
# abbreviation of a product word.
EXACT, PREFIX, SHORT_PREFIX, ABBREVIATION = 1.0, 0.85, 0.6, 0.7
# convention: each product word left unmatched costs this much, up to EXTRA_MAX words, so the
# plainest product wins (more than AMBIGUOUS_MARGIN: one extra word tells two products apart);
# a number on both sides, or the first words matching, adds BONUS.
EXTRA_PENALTY, EXTRA_MAX, BONUS = 0.06, 5, 0.05
# convention: words ignored on both sides (Spanish and English articles and prepositions).
STOPWORDS = frozenset(
    "de del la las el los en con y al a para por un una the of and with in".split()
)
# convention: pack and format words: not part of a product's identity, so a sitemap row
# ("... hacendado pack 6") and its Open Food Facts row are one product.
PACK_WORDS = frozenset(
    "pack brick bricks botella botellas bote lata latas tarro bandeja paquete bolsa caja malla "
    "garrafa sobre sobres granel pieza piezas racimo docena aprox x g gr kg mg ml cl l ud uds "
    "unidad unidades".split()
)
# convention: the first word of a receipt line that is not a product (totals, payment, the bag).
RECEIPT_WORDS = frozenset(
    "total subtotal iva base cuota tarjeta efectivo cambio entregado entrega importe descuento "
    "ahorro factura ticket bolsa bolsas devolucion".split()
)
WORD = re.compile(r"[a-z]+|[0-9]+")
COUNT = re.compile(r"^\s*([0-9]{1,3})\s+(?=\D)")
WEIGHT = re.compile(r"([0-9]+[.,][0-9]+|[0-9]+)\s*kg\b", re.I)
# Money: a decimal with 2 digits, with or without a currency or per-kilo mark.
MONEY = re.compile(
    r"[0-9]+[.,][0-9]{2}(?![0-9])\s*(?:€|eur\b)?(?:\s*/\s*kg\b)?|€\s*/\s*kg\b|€", re.I
)


def words(text: str) -> list[str]:
    """Folded words, split at punctuation and between letters and digits ("TRIGO50%" -> trigo,
    50), without stopwords."""
    return [w for w in WORD.findall(fold(text)) if w not in STOPWORDS]


@dataclass
class _Indexed:
    row: Cached
    words: list[str]
    identity: tuple[str, ...]
    head: str


def _index(rows: list[Cached]) -> list[_Indexed]:
    indexed = []
    for row in rows:
        names = words(row.product_name)
        brand = set(words(row.brand))
        identity, previous = [], ""
        for word in names:
            # "pack 6", "x 6": the number belongs to the pack word.
            pack_number = word.isdigit() and previous in PACK_WORDS
            if word not in brand and word not in PACK_WORDS and not pack_number:
                identity.append(word)
            previous = word if word in PACK_WORDS else ""
        content = [w for w in identity if not w.isdigit()]
        indexed.append(_Indexed(row, names, tuple(identity), content[0] if content else ""))
    return indexed


def _word_score(word: str, other: str) -> float:
    if word == other or word.rstrip("s") == other.rstrip("s"):
        return EXACT
    if (word.endswith("es") and word[:-2] == other) or (
        other.endswith("es") and other[:-2] == word
    ):
        return EXACT  # limones / limon (accents are already folded)
    if other.startswith(word):
        return PREFIX if len(word) >= FULL_WORD_LETTERS else SHORT_PREFIX
    if len(word) >= FULL_WORD_LETTERS and word[0] == other[0] and len(other) > len(word):
        letters = iter(other)
        if all(c in letters for c in word):
            return ABBREVIATION
    return 0.0


def _score(query: list[str], item: _Indexed) -> float:
    text = [w for w in query if not w.isdigit()]
    numbers = [w for w in query if w.isdigit()]
    if not text:
        return 0.0
    free = list(item.words)
    total = weight_sum = 0.0
    first_hit = ""
    i = 0
    while i < len(text):
        best, best_at, used = 0.0, -1, 1
        for at, other in enumerate(free):
            if not other.isdigit():
                score = _word_score(text[i], other)
                if score > best:
                    best, best_at, used = score, at, 1
                # Two receipt words may abbreviate one product word ("SEMI DESN").
                if i + 1 < len(text) and other.startswith(joined := text[i] + text[i + 1]):
                    score = _word_score(joined, other)
                    if score >= best:
                        best, best_at, used = score, at, 2
        weight = sum(min(len(w), FULL_WORD_LETTERS) for w in text[i : i + used])
        weight /= FULL_WORD_LETTERS
        weight_sum += weight
        if best_at >= 0:
            if i == 0:
                first_hit = free[best_at]
            free.pop(best_at)  # each product word answers one receipt word
        total += weight * best
        i += used
    score = total / weight_sum
    if score == 0:
        return 0.0
    extra = sum(1 for w in item.identity if w in free and not w.isdigit())
    score -= EXTRA_PENALTY * min(extra, EXTRA_MAX)
    if any(n in free for n in numbers):
        score += BONUS
    if first_hit and first_hit == item.head:
        score += BONUS
    return round(max(0.0, score), 3)  # ranked unclamped; shown at most 1


def _candidates(query: list[str], indexed: list[_Indexed]) -> list[tuple[float, _Indexed]]:
    """Scored products at or over MATCH_MIN, one per product (same chain and identity words):
    its best score, represented by a row with values when one has them."""
    groups: dict[tuple[str, tuple[str, ...]], list[tuple[float, _Indexed]]] = {}
    for item in indexed:
        score = _score(query, item)
        if score >= MATCH_MIN:
            groups.setdefault((fold(item.row.chain), item.identity), []).append((score, item))
    best = []
    for members in groups.values():
        top = max(score for score, _ in members)
        rep = max(members, key=lambda m: (m[1].row.has_values, m[0], -len(m[1].words)))
        best.append((top, rep[1]))
    best.sort(key=lambda c: (-c[0], len(c[1].words), fold(c[1].row.product_name)))
    return best


def _view(score: float, item: _Indexed) -> dict:
    row = item.row
    return {
        "chain": row.chain,
        "product_name": row.product_name,
        "brand": row.brand,
        "score": min(1.0, score),
        "ean": row.ean,
        "pack_size": row.pack_size,
        "pack_unit": row.pack_unit,
        "has_values": row.has_values,
        "food": row.food,
        "source": row.source,
        "nutrition_source": row.nutrition_source,
        "url": row.url,
        "key": row.key,
    }


def _parse(line: str) -> tuple[int, float | None, str]:
    """(count, weight in kg or None, the words left) of one receipt line; money dropped."""
    count = COUNT.match(line)
    rest = line[count.end() :] if count else line
    weight = WEIGHT.search(rest)
    if weight:
        rest = rest[: weight.start()] + " " + rest[weight.end() :]
    rest = MONEY.sub(" ", rest)
    kilos = float(weight.group(1).replace(",", ".")) if weight else None
    return (int(count.group(1)) if count else 1), kilos, rest


def receipt(lines: list[str], rows: list[Cached]) -> list[dict]:
    indexed = _index(rows)
    results = []
    for line in lines:
        if not line.strip():
            continue
        count, kilos, rest = _parse(line)
        query = words(rest)
        result = {"line": " ".join(rest.split()), "quantity": count, "weight_kg": kilos}
        found = _candidates(query, indexed)
        # A total, tax, bag or discount line, unless a product's own name (food or unknown) holds
        # its first word and more ("BASE PIZZA"; not "BASE 21%", "BOLSA" or "DESCUENTO LECHE").
        text = [w for w in query if not w.isdigit()]
        product = len(text) > 1 and any(
            f.row.food != "no" and any(_word_score(text[0], w) == EXACT for w in f.identity)
            for _, f in found
        )
        if query and query[0] in RECEIPT_WORDS and not product:
            results.append(result | {"status": "non_food", "ask": False, "candidates": []})
            continue
        shown = [_view(score, item) for score, item in found[:CANDIDATES]]
        close = [f.row for s, f in found if found[0][0] - s < AMBIGUOUS_MARGIN - 1e-9]
        if not found:
            status = "no_match"
        elif all(r.food == "no" for r in close):
            status = "non_food"  # a rival that is or may be food makes the line ambiguous
        elif len(close) > 1:
            status = "ambiguous"
        else:
            status = "matched"
        ask = status in ("ambiguous", "no_match")
        results.append(result | {"status": status, "ask": ask, "candidates": shown})
    return results


def search(query_words: list[str], rows: list[Cached], limit: int = SEARCH_LIMIT) -> list[dict]:
    query = words(" ".join(query_words))
    if not any(not w.isdigit() for w in query):
        raise ValueError("supermarkets search needs at least one word")
    return [_view(score, item) for score, item in _candidates(query, _index(rows))[:limit]]
