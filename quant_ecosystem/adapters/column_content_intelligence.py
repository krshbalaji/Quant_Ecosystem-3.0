"""Profile CSV column values without retaining or exporting raw samples.

This module identifies value shapes and semantic markers. Numeric values alone
do not reveal which financial metric a column represents.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Tuple


_METRIC_LABELS = {
    "revenue": "revenue",
    "sales": "revenue",
    "net sales": "revenue",
    "operating revenue": "revenue",
    "pat": "net_profit",
    "net profit": "net_profit",
    "profit after tax": "net_profit",
    "net income": "net_profit",
    "pbt": "profit_before_tax",
    "profit before tax": "profit_before_tax",
    "ebitda": "ebitda",
    "ebit": "operating_profit",
    "operating profit": "operating_profit",
    "roe": "return_on_equity",
    "return on equity": "return_on_equity",
    "roce": "return_on_capital_employed",
    "return on capital employed": "return_on_capital_employed",
    "eps": "earnings_per_share",
    "earnings per share": "earnings_per_share",
}

_PERIOD_RE = re.compile(
    r"^(?:FY\s*\d{2,4}(?:[-/]\d{2,4})?|Q[1-4]\s*(?:FY\s*\d{2,4})?|TTM)$",
    re.IGNORECASE,
)
_ISIN_RE = re.compile(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$")
_NUMBER_RE = re.compile(r"^[+-]?\d[\d,]*(?:\.\d+)?$")


@dataclass(frozen=True)
class ColumnContentProfile:
    sample_count: int
    non_empty_count: int
    distinct_count: int
    content_shape: str
    type_counts: Tuple[Tuple[str, int], ...]
    role_candidates: Tuple[str, ...]
    observed_currencies: Tuple[str, ...]
    observed_scales: Tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "sample_count": self.sample_count,
            "non_empty_count": self.non_empty_count,
            "distinct_count": self.distinct_count,
            "content_shape": self.content_shape,
            "type_counts": {kind: count for kind, count in self.type_counts},
            "role_candidates": list(self.role_candidates),
            "observed_currencies": list(self.observed_currencies),
            "observed_scales": list(self.observed_scales),
            "raw_values_retained": False,
        }


def _clean_label(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).casefold().strip()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def _is_empty_value(value: str) -> bool:
    text = unicodedata.normalize("NFKC", value).strip()
    label = _clean_label(text)
    return not text or label in {
        "", "na", "n a", "nan", "null", "none", "not available",
        "not reported", "not disclosed",
    }


def _numeric_payload(value: str) -> bool:
    text = value.strip()
    for symbol in ("₹", "$", "€", "£", "%"):
        text = text.replace(symbol, "")
    text = re.sub(
        r"\b(?:INR|USD|EUR|GBP|RS|RUPEES?|CRORES?|CR|LAKHS?|LACS?|MILLION|MN|BILLION|BN|THOUSAND)\b",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = text.strip().replace(" ", "")
    if not _NUMBER_RE.fullmatch(text):
        return False
    groups = text.lstrip("+-").split(".", 1)[0].split(",")
    if len(groups) > 1:
        western = 1 <= len(groups[0]) <= 3 and all(
            len(group) == 3 for group in groups[1:]
        )
        indian = (
            1 <= len(groups[0]) <= 2
            and len(groups) >= 3
            and all(len(group) == 2 for group in groups[1:-1])
            and len(groups[-1]) == 3
        )
        if not (western or indian):
            return False
    return True


def _classify_cell(value: str) -> Tuple[str, Tuple[str, ...], Tuple[str, ...], Tuple[str, ...]]:
    raw = unicodedata.normalize("NFKC", value).strip()
    if _is_empty_value(raw):
        return "EMPTY", (), (), ()
    upper = raw.upper()
    label = _clean_label(raw)

    if _PERIOD_RE.fullmatch(upper.replace("–", "-").replace("/", "-")):
        return "REPORTING_PERIOD", ("reporting_period",), (), ()
    if label in {"consolidated", "standalone", "separate"}:
        return "CONSOLIDATION_BASIS", ("consolidation_basis",), (), ()

    metric = _METRIC_LABELS.get(label)
    if metric:
        return "METRIC_NAME", ("metric_name", metric), (), ()

    if _ISIN_RE.fullmatch(upper):
        return "SECURITY_IDENTIFIER", ("security_identifier", "isin"), (), ()
    if (
        re.fullmatch(r"[A-Z][A-Z0-9&.-]{2,20}", upper)
        and any(character.isdigit() for character in upper)
        and any(character in upper for character in "-.&")
    ):
        return "SECURITY_IDENTIFIER", ("security_identifier", "ticker_like"), (), ()

    if re.fullmatch(r"[+-]?\d+(?:\.\d+)?\s*%", raw):
        return "PERCENTAGE_VALUE", ("percentage_value",), (), ()

    currencies = []
    currency_patterns = (
        ("INR", r"₹|\bINR\b|\bRS\.?\b|\bRUPEES?\b"),
        ("USD", r"\$|\bUSD\b"),
        ("EUR", r"€|\bEUR\b"),
        ("GBP", r"£|\bGBP\b"),
    )
    for code, pattern in currency_patterns:
        if re.search(pattern, raw, re.IGNORECASE):
            currencies.append(code)

    scales = []
    for scale, pattern in (
        ("crore", r"\bCRORES?\b|\bCR\.?\b"),
        ("lakh", r"\bLAKHS?\b|\bLACS?\b"),
        ("million", r"\bMILLION\b|\bMN\b"),
        ("billion", r"\bBILLION\b|\bBN\b"),
        ("thousand", r"\bTHOUSAND\b"),
    ):
        if re.search(pattern, raw, re.IGNORECASE):
            scales.append(scale)

    if _numeric_payload(raw):
        if currencies:
            return "CURRENCY_AMOUNT", ("currency_amount",), tuple(currencies), tuple(scales)
        if scales:
            return "SCALED_AMOUNT", ("scaled_amount", "numeric_value"), (), tuple(scales)
        return "NUMERIC_VALUE", ("numeric_value",), (), ()

    for pattern in (
        r"\d{4}-\d{2}-\d{2}",
        r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}",
        r"\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}",
    ):
        if re.fullmatch(pattern, raw):
            return "DATE_VALUE", ("date_value",), (), ()

    if label in {"true", "false", "yes", "no", "y", "n"}:
        return "BOOLEAN_VALUE", ("boolean_value",), (), ()

    return "TEXT_VALUE", ("text_value",), (), ()


def profile_column_values(values: Iterable[object]) -> ColumnContentProfile:
    samples = ["" if value is None else str(value).strip() for value in values]
    non_empty = [value for value in samples if not _is_empty_value(value)]
    if not non_empty:
        return ColumnContentProfile(
            sample_count=len(samples),
            non_empty_count=0,
            distinct_count=0,
            content_shape="EMPTY",
            type_counts=(),
            role_candidates=(),
            observed_currencies=(),
            observed_scales=(),
        )

    kinds = []
    roles = []
    currencies = []
    scales = []
    for value in non_empty:
        kind, cell_roles, cell_currencies, cell_scales = _classify_cell(value)
        kinds.append(kind)
        roles.extend(cell_roles)
        currencies.extend(cell_currencies)
        scales.extend(cell_scales)

    counts = Counter(kinds)
    dominant_kind, dominant_count = counts.most_common(1)[0]
    shape = dominant_kind if len(counts) == 1 else "MIXED"
    return ColumnContentProfile(
        sample_count=len(samples),
        non_empty_count=len(non_empty),
        distinct_count=len(set(non_empty)),
        content_shape=shape,
        type_counts=tuple(sorted(counts.items())),
        role_candidates=tuple(dict.fromkeys(roles)),
        observed_currencies=tuple(sorted(set(currencies))),
        observed_scales=tuple(sorted(set(scales))),
    )
