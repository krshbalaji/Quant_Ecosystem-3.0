"""Map explicitly configured CSV fields to unverified MB2 evidence candidates.

Candidates are staging records only. They are not mb2.evidence-ref.v1 records,
have no canonical company_id, and cannot be scored or published.
"""

from __future__ import annotations

import csv
import difflib
import hashlib
import io
import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Optional, Sequence, Tuple

from .column_content_intelligence import ColumnContentProfile, profile_column_values
from .screener_csv_ingest import ScreenerCsvBatch


_ALLOWED_PARSERS = {"decimal", "percentage"}
_ALLOWED_BASES = {"STANDALONE", "CONSOLIDATED", "UNKNOWN"}


_UNIT_REPLACEMENTS = {
    "rs": "inr",
    "rupee": "inr",
    "rupees": "inr",
    "cr": "crore",
    "crores": "crore",
    "lac": "lakh",
    "lacs": "lakh",
    "lakhs": "lakh",
    "mn": "million",
    "bn": "billion",
}

_META_WORDS = {
    "as", "of", "for", "in", "the", "fy", "q", "ttm", "annual",
    "quarter", "quarterly", "year", "consolidated", "standalone",
    "separate", "percent", "percentage", "inr", "usd", "eur", "gbp",
    "crore", "lakh", "million", "billion", "thousand", "rs", "rupee",
    "rupees", "cr", "lac", "lacs", "lakhs", "mn", "bn",
}

_FIELD_LABELS = {
    "revenue": "Revenue",
    "net_profit": "Net profit",
    "profit_before_tax": "Profit before tax",
    "operating_profit": "Operating profit",
    "ebitda": "EBITDA",
    "gross_profit": "Gross profit",
    "revenue_growth": "Revenue growth",
    "net_profit_growth": "Net profit growth",
    "return_on_equity": "Return on equity",
    "return_on_capital_employed": "Return on capital employed",
    "earnings_per_share": "Earnings per share",
    "debt_to_equity": "Debt to equity",
    "total_debt": "Total debt",
    "operating_cash_flow": "Operating cash flow",
    "net_profit_margin": "Net profit margin",
    "gross_margin": "Gross margin",
    "dividend_yield": "Dividend yield",
    "book_value": "Book value",
    "book_value_per_share": "Book value per share",
    "promoter_holding": "Promoter holding",
}

_CURRENCY_REQUIRED_FIELDS = {
    "revenue", "net_profit", "profit_before_tax", "operating_profit",
    "ebitda", "gross_profit", "earnings_per_share", "total_debt",
    "operating_cash_flow", "book_value", "book_value_per_share",
}

_FUZZY_LABELS = (
    ("company_name", "company name"),
    ("nse_code", "nse symbol"),
    ("bse_code", "bse code"),
    ("industry", "industry"),
    ("revenue", "revenue"),
    ("revenue", "net sales"),
    ("net_profit", "net profit"),
    ("net_profit", "profit after tax"),
    ("profit_before_tax", "profit before tax"),
    ("operating_profit", "operating profit"),
    ("ebitda", "ebitda"),
    ("return_on_equity", "return on equity"),
    ("return_on_equity", "roe"),
    ("return_on_capital_employed", "roce"),
    ("earnings_per_share", "earnings per share"),
    ("debt_to_equity", "debt to equity"),
    ("operating_cash_flow", "operating cash flow"),
    ("market_cap", "market cap"),
    ("price_to_earnings", "pe ratio"),
    ("book_value_per_share", "book value per share"),
    ("dividend_yield", "dividend yield"),
)

_METADATA_ALIASES = {
    "reporting_period": {
        "period", "reporting period", "financial year", "fiscal year",
        "quarter", "year", "as of date",
    },
    "unit_or_currency": {"unit", "units", "currency", "measure unit"},
    "consolidation_basis": {
        "basis", "scope", "consolidation basis", "financial basis",
    },
    "source_reference": {
        "source", "source url", "citation", "filing", "source reference",
        "reference",
    },
    "metric_name": {"metric", "metric name", "measure", "field"},
    "metric_value": {"value", "raw value", "reported value", "amount"},
    "notes": {"note", "notes", "remark", "remarks", "description"},
}


@dataclass(frozen=True)
class ColumnDiscovery:
    """One source header and its explicit discovery outcome."""

    column_index: int
    source_header_exact: str
    normalized_header: str
    decision: str
    canonical_field: Optional[str]
    candidate_fields: Tuple[str, ...]
    suggested_fields: Tuple[str, ...]
    category: str
    match_method: str
    reporting_period: Optional[str]
    unit: Optional[str]
    currency: Optional[str]
    scale: Optional[str]
    consolidation_basis: Optional[str]
    promotion_status: str
    unresolved_metadata: Tuple[str, ...]
    reason: str
    content_profile: Optional[ColumnContentProfile]
    content_consistency: str

    def to_dict(self) -> dict:
        return {
            "column_index": self.column_index,
            "source_header_exact": self.source_header_exact,
            "normalized_header": self.normalized_header,
            "decision": self.decision,
            "canonical_field": self.canonical_field,
            "candidate_fields": list(self.candidate_fields),
            "suggested_fields": list(self.suggested_fields),
            "category": self.category,
            "match_method": self.match_method,
            "reporting_period": self.reporting_period,
            "unit": self.unit,
            "currency": self.currency,
            "scale": self.scale,
            "consolidation_basis": self.consolidation_basis,
            "promotion_status": self.promotion_status,
            "unresolved_metadata": list(self.unresolved_metadata),
            "reason": self.reason,
            "content_profile": (
                self.content_profile.to_dict() if self.content_profile else None
            ),
            "content_consistency": self.content_consistency,
        }


@dataclass(frozen=True)
class ColumnDiscoveryReport:
    header_count: int
    columns: Tuple[ColumnDiscovery, ...]

    def to_dict(self) -> dict:
        return {
            "header_count": self.header_count,
            "identified_count": sum(
                column.decision in {"IDENTIFIED", "IDENTIFIED_BY_CONTENT"}
                for column in self.columns
            ),
            "content_type_only_count": sum(
                column.decision == "CONTENT_TYPE_ONLY" for column in self.columns
            ),
            "content_conflict_count": sum(
                column.content_consistency in {"CONTENT_CONFLICT", "MIXED_REVIEW"}
                for column in self.columns
            ),
            "ambiguous_count": sum(
                column.decision.startswith("AMBIGUOUS")
                for column in self.columns
            ),
            "unmapped_count": sum(
                column.decision in {"UNMAPPED_VISIBLE", "NEAR_MATCH_REVIEW"}
                for column in self.columns
            ),
            "needs_metadata_count": sum(
                column.promotion_status == "NEEDS_METADATA"
                for column in self.columns
            ),
            "all_headers_represented": len(self.columns) == self.header_count,
            "columns": [column.to_dict() for column in self.columns],
        }


def _header_tokens(header: str) -> Tuple[str, ...]:
    text = unicodedata.normalize("NFKC", header).casefold()
    text = text.replace("₹", " inr ").replace("$", " usd ")
    text = text.replace("€", " eur ").replace("£", " gbp ")
    text = text.replace("%", " percent ").replace("&", " and ")
    tokens = re.findall(r"[a-z]+|[0-9]+", text)
    return tuple(_UNIT_REPLACEMENTS.get(token, token) for token in tokens)


def _semantic_tokens(header: str) -> Tuple[str, ...]:
    tokens = _header_tokens(header)
    return tuple(
        token for token in tokens
        if token not in _META_WORDS and not token.isdigit()
    )


def _has_phrase(tokens: Tuple[str, ...], phrase: str) -> bool:
    phrase_tokens = tuple(phrase.split())
    width = len(phrase_tokens)
    return any(
        tokens[index:index + width] == phrase_tokens
        for index in range(len(tokens) - width + 1)
    )


def _identity_or_metadata_field(
    header: str, tokens: Tuple[str, ...]
) -> Optional[Tuple[str, str, str, str]]:
    joined = " ".join(tokens)

    company_aliases = {
        "company", "company name", "name", "issuer", "issuer name",
        "stock name", "security name", "scrip name",
    }
    if joined in company_aliases:
        return "company_name", "identity", "exact_or_alias", "display identity only"

    code_words = {"code", "symbol", "ticker", "scrip", "trading"}
    if "nse" in tokens and any(word in code_words for word in tokens):
        return "nse_code", "identity", "exchange_alias", "NSE identifier candidate"
    if "bse" in tokens and any(word in code_words for word in tokens):
        return "bse_code", "identity", "exchange_alias", "BSE identifier candidate"
    if joined in {"symbol", "ticker", "scrip code"}:
        return None, "identity", "ambiguous_alias", "exchange is unspecified"

    if joined in {"industry", "industry name", "sector", "sector name", "business sector"}:
        return "industry", "context", "exact_or_alias", "classification label only"

    for field, aliases in _METADATA_ALIASES.items():
        if joined in aliases:
            return field, "metadata", "exact_or_alias", "metadata column identified"

    return None


def _classify_metric(
    tokens: Tuple[str, ...]
) -> Tuple[Optional[str], Tuple[str, ...], str, str, str]:
    joined = " ".join(tokens)
    if not tokens:
        return None, (), "unknown", "none", "header has no recognizable label"

    if "growth" in tokens:
        if any(word in tokens for word in ("revenue", "sales", "turnover")):
            return "revenue_growth", ("revenue_growth",), "fundamental_metric", "token_alias", "growth qualifier distinguishes a rate from revenue"
        if any(word in tokens for word in ("profit", "pat", "earnings", "income")):
            return "net_profit_growth", ("net_profit_growth",), "fundamental_metric", "token_alias", "growth qualifier distinguishes a rate from profit"
        return None, ("revenue_growth", "net_profit_growth"), "fundamental_metric", "ambiguous", "growth metric lacks a named base"

    if "margin" in tokens:
        if "pat" in tokens or ("net" in tokens and "profit" in tokens):
            return "net_profit_margin", ("net_profit_margin",), "fundamental_metric", "token_alias", "net profit margin identified"
        if "gross" in tokens:
            return "gross_margin", ("gross_margin",), "fundamental_metric", "token_alias", "gross margin identified"
        return None, ("gross_margin", "net_profit_margin"), "fundamental_metric", "ambiguous", "margin type is unspecified"

    if "roe" in tokens or _has_phrase(tokens, "return on equity") or _has_phrase(tokens, "return on net worth"):
        return "return_on_equity", ("return_on_equity",), "fundamental_metric", "alias", "return-on-equity alias identified"
    if "roce" in tokens or _has_phrase(tokens, "return on capital employed"):
        return "return_on_capital_employed", ("return_on_capital_employed",), "fundamental_metric", "alias", "return-on-capital-employed alias identified"
    if "ebitda" in tokens:
        return "ebitda", ("ebitda",), "fundamental_metric", "alias", "EBITDA alias identified"
    if "eps" in tokens or _has_phrase(tokens, "earnings per share"):
        return "earnings_per_share", ("earnings_per_share",), "fundamental_metric", "alias", "earnings-per-share alias identified"
    if "pat" in tokens or _has_phrase(tokens, "profit after tax") or _has_phrase(tokens, "net profit") or _has_phrase(tokens, "net income") or _has_phrase(tokens, "net earnings"):
        return "net_profit", ("net_profit",), "fundamental_metric", "alias", "net-profit alias identified"
    if "pbt" in tokens or _has_phrase(tokens, "profit before tax") or _has_phrase(tokens, "pre tax profit"):
        return "profit_before_tax", ("profit_before_tax",), "fundamental_metric", "alias", "profit-before-tax alias identified"
    if "ebit" in tokens or _has_phrase(tokens, "operating profit"):
        return "operating_profit", ("operating_profit",), "fundamental_metric", "alias", "operating-profit alias identified"
    if _has_phrase(tokens, "gross profit"):
        return "gross_profit", ("gross_profit",), "fundamental_metric", "alias", "gross-profit alias identified"
    if "cfo" in tokens or _has_phrase(tokens, "operating cash flow") or _has_phrase(tokens, "cash from operations") or _has_phrase(tokens, "cash flow from operations"):
        return "operating_cash_flow", ("operating_cash_flow",), "fundamental_metric", "alias", "operating cash-flow alias identified"
    if _has_phrase(tokens, "debt to equity") or _has_phrase(tokens, "debt equity"):
        return "debt_to_equity", ("debt_to_equity",), "fundamental_metric", "alias", "debt-to-equity alias identified"
    if _has_phrase(tokens, "dividend yield"):
        return "dividend_yield", ("dividend_yield",), "fundamental_metric", "alias", "dividend-yield alias identified"
    if _has_phrase(tokens, "promoter holding"):
        return "promoter_holding", ("promoter_holding",), "fundamental_metric", "alias", "promoter-holding alias identified"
    if _has_phrase(tokens, "market cap") or "mcap" in tokens or _has_phrase(tokens, "market capitalization") or _has_phrase(tokens, "market capitalisation"):
        return "market_cap", ("market_cap",), "market_metric", "alias", "market-cap alias identified"
    if _has_phrase(tokens, "book value per share") or "bvps" in tokens:
        return "book_value_per_share", ("book_value_per_share",), "fundamental_metric", "alias", "book-value-per-share alias identified"
    if _has_phrase(tokens, "book value"):
        return "book_value", ("book_value",), "fundamental_metric", "alias", "book-value alias identified"
    if _has_phrase(tokens, "pe ratio") or _has_phrase(tokens, "price earnings") or "pe" in tokens or tokens == ("p", "e"):
        return "price_to_earnings", ("price_to_earnings",), "market_metric", "alias", "price-to-earnings alias identified"
    if "price" in tokens or "ltp" in tokens or "close" in tokens:
        if "previous" in tokens or "prev" in tokens:
            return "previous_close", ("previous_close",), "market_metric", "token_alias", "previous-close mark identified"
        if "current" in tokens or "ltp" in tokens or _has_phrase(tokens, "last traded") or "closing" in tokens:
            return "current_price", ("current_price",), "market_metric", "token_alias", "current or closing price alias identified"
        return None, ("current_price", "previous_close", "other_price"), "market_metric", "ambiguous", "price type is unspecified"
    if "revenue" in tokens or "sales" in tokens or "turnover" in tokens:
        if any(word in tokens for word in ("cost", "expense", "return", "growth")):
            return None, ("revenue", "other_sales_measure"), "fundamental_metric", "ambiguous", "sales-like header has a conflicting qualifier"
        return "revenue", ("revenue",), "fundamental_metric", "alias", "revenue or sales alias identified"
    if tokens == ("profit",) or "profit" in tokens:
        return None, ("net_profit", "operating_profit", "profit_before_tax"), "fundamental_metric", "ambiguous", "profit type is unspecified"
    if _has_phrase(tokens, "total income") or tokens == ("income",):
        return None, ("revenue", "other_income"), "fundamental_metric", "ambiguous", "income type is unspecified"

    return None, (), "unknown", "none", "no supported semantic alias"


def _fuzzy_suggestions(semantic_text: str) -> Tuple[str, ...]:
    if not semantic_text:
        return ()
    scored = []
    for field, alias in _FUZZY_LABELS:
        score = difflib.SequenceMatcher(None, semantic_text, alias).ratio()
        if score >= 0.72:
            scored.append((score, field))
    scored.sort(reverse=True)
    output = []
    for _, field in scored:
        if field not in output:
            output.append(field)
        if len(output) == 3:
            break
    return tuple(output)


def _period_from_header(header: str) -> Optional[str]:
    text = unicodedata.normalize("NFKC", header).upper()
    text = text.replace("–", "-").replace("—", "-").replace("−", "-")
    fiscal = re.search(r"\bFY\s*([0-9]{2,4}(?:\s*[-/]\s*[0-9]{2,4})?)\b", text)
    quarter = re.search(r"\bQ[1-4]\b", text)
    if fiscal and quarter:
        fiscal_text = re.sub(r"\s+", "", fiscal.group(0)).replace("/", "-")
        return f"{quarter.group(0)} {fiscal_text}"
    if fiscal:
        return re.sub(r"\s+", "", fiscal.group(0)).replace("/", "-")
    if re.search(r"\bTTM\b", text):
        return "TTM"
    return None


def _unit_from_header(
    header: str,
) -> Tuple[Optional[str], Optional[str], Optional[str], str]:
    text = unicodedata.normalize("NFKC", header).casefold()
    tokens = set(_header_tokens(header))
    currencies = set()
    if "inr" in tokens or "₹" in text:
        currencies.add("INR")
    if "usd" in tokens or "$" in text:
        currencies.add("USD")
    if "eur" in tokens or "€" in text:
        currencies.add("EUR")
    if "gbp" in tokens or "£" in text:
        currencies.add("GBP")

    scales = tokens.intersection({"crore", "lakh", "million", "billion", "thousand"})
    if len(currencies) > 1 or len(scales) > 1:
        return None, None, None, "AMBIGUOUS"
    if "percent" in tokens:
        if currencies:
            return None, None, None, "AMBIGUOUS"
        return "percent", None, None, "EXPLICIT"
    currency = next(iter(currencies)) if currencies else None
    scale = next(iter(scales)) if scales else None
    if currency and scale:
        return f"{currency} {scale}", currency, scale, "EXPLICIT"
    if currency:
        return currency, currency, None, "EXPLICIT"
    if scale:
        return scale, None, scale, "MISSING_CURRENCY"
    return None, None, None, "MISSING"


def _basis_from_header(header: str) -> Tuple[Optional[str], str]:
    tokens = set(_header_tokens(header))
    consolidated = "consolidated" in tokens
    standalone = "standalone" in tokens
    if consolidated and standalone:
        return None, "AMBIGUOUS"
    if consolidated:
        return "CONSOLIDATED", "EXPLICIT"
    if standalone:
        return "STANDALONE", "EXPLICIT"
    return None, "MISSING"


def _content_consistency(
    canonical_field: Optional[str],
    category: str,
    unit: Optional[str],
    currency: Optional[str],
    profile: Optional[ColumnContentProfile],
) -> str:
    if profile is None:
        return "NOT_ANALYZED"
    shape = profile.content_shape
    if shape == "EMPTY":
        return "EMPTY_CONTENT"
    if shape == "MIXED":
        return "MIXED_REVIEW"

    if category == "fundamental_metric":
        percent_fields = {
            "revenue_growth", "net_profit_growth", "return_on_equity",
            "return_on_capital_employed", "net_profit_margin", "gross_margin",
            "dividend_yield", "promoter_holding",
        }
        if canonical_field in percent_fields:
            if shape == "PERCENTAGE_VALUE":
                return "CORROBORATES"
            if shape == "NUMERIC_VALUE" and unit == "percent":
                return "CORROBORATES"
            return "CONTENT_CONFLICT"
        if canonical_field in _CURRENCY_REQUIRED_FIELDS:
            if shape not in {"NUMERIC_VALUE", "CURRENCY_AMOUNT", "SCALED_AMOUNT"}:
                return "CONTENT_CONFLICT"
            if currency and profile.observed_currencies:
                if any(value != currency for value in profile.observed_currencies):
                    return "CONTENT_CONFLICT"
            return "CORROBORATES"
        if shape in {"NUMERIC_VALUE", "PERCENTAGE_VALUE", "CURRENCY_AMOUNT"}:
            return "CORROBORATES"
        return "CONTENT_CONFLICT"

    expected = {
        "company_name": {"TEXT_VALUE"},
        "nse_code": {"SECURITY_IDENTIFIER", "NUMERIC_IDENTIFIER", "NUMERIC_VALUE", "TEXT_VALUE"},
        "bse_code": {"SECURITY_IDENTIFIER", "NUMERIC_IDENTIFIER", "NUMERIC_VALUE", "TEXT_VALUE"},
        "industry": {"TEXT_VALUE"},
        "reporting_period": {"REPORTING_PERIOD"},
        "consolidation_basis": {"CONSOLIDATION_BASIS"},
        "metric_name": {"METRIC_NAME"},
        "source_reference": {"TEXT_VALUE"},
        "unit_or_currency": {"TEXT_VALUE", "CURRENCY_AMOUNT"},
        "metric_value": {
            "NUMERIC_VALUE", "PERCENTAGE_VALUE", "CURRENCY_AMOUNT", "SCALED_AMOUNT"
        },
    }
    if canonical_field in expected:
        return "CORROBORATES" if shape in expected[canonical_field] else "CONTENT_CONFLICT"
    return "CONTENT_ONLY"


def _content_only_classification(
    profile: Optional[ColumnContentProfile],
) -> Tuple[Optional[str], Tuple[str, ...], str, str]:
    if profile is None or profile.content_shape == "EMPTY":
        return None, (), "unknown", "UNMAPPED_VISIBLE"
    content_roles = {
        "REPORTING_PERIOD": ("reporting_period", "metadata", "IDENTIFIED_BY_CONTENT"),
        "CONSOLIDATION_BASIS": ("consolidation_basis", "metadata", "IDENTIFIED_BY_CONTENT"),
        "METRIC_NAME": ("metric_name", "metadata", "IDENTIFIED_BY_CONTENT"),
        "SECURITY_IDENTIFIER": ("security_identifier", "identity", "IDENTIFIED_BY_CONTENT"),
    }
    if profile.content_shape in content_roles:
        field, category, decision = content_roles[profile.content_shape]
        candidates = tuple(
            dict.fromkeys((field,) + profile.role_candidates)
        )
        return field, candidates, category, decision
    return (
        None,
        profile.role_candidates,
        "content_type",
        "CONTENT_TYPE_ONLY",
    )


def _discover_one_header(
    column_index: int,
    header: str,
    duplicate: bool = False,
    content_profile: Optional[ColumnContentProfile] = None,
) -> ColumnDiscovery:
    header = str(header or "")
    all_tokens = _header_tokens(header)
    normalized = " ".join(all_tokens)
    identity = _identity_or_metadata_field(header, all_tokens)
    if identity:
        canonical, category, method, reason = identity
        decision = "IDENTIFIED"
        candidates = (canonical,)
        suggestions = ()
    else:
        semantic = _semantic_tokens(header)
        canonical, candidates, category, method, reason = _classify_metric(semantic)
        decision = "IDENTIFIED" if canonical else ("AMBIGUOUS" if candidates else "UNMAPPED_VISIBLE")
        if not canonical and not candidates:
            suggestions = _fuzzy_suggestions(" ".join(semantic))
            if suggestions:
                decision = "NEAR_MATCH_REVIEW"
                method = "fuzzy_suggestion"
                reason = "possible alias shown for review; no automatic assignment"
        else:
            suggestions = ()

    period = _period_from_header(header)
    unit, currency, scale, unit_status = _unit_from_header(header)
    basis, basis_status = _basis_from_header(header)

    if content_profile:
        if not unit and content_profile.content_shape == "PERCENTAGE_VALUE":
            unit, unit_status = "percent", "CONTENT_EXPLICIT"
        elif content_profile.observed_currencies:
            if len(content_profile.observed_currencies) == 1:
                content_currency = content_profile.observed_currencies[0]
                content_scale = (
                    content_profile.observed_scales[0]
                    if len(content_profile.observed_scales) == 1
                    else None
                )
                if currency is None and unit_status in {"MISSING", "MISSING_CURRENCY"}:
                    currency = content_currency
                    scale = scale or content_scale
                    unit = f"{currency} {scale}" if scale else currency
                    unit_status = "CONTENT_EXPLICIT"
                elif currency and currency != content_currency:
                    unit_status = "AMBIGUOUS"
            elif len(content_profile.observed_currencies) > 1:
                unit_status = "AMBIGUOUS"

    unresolved = []
    if category == "fundamental_metric":
        if not period:
            unresolved.append("reporting_period")
        if not unit:
            unresolved.append("unit")
        if unit_status in {"AMBIGUOUS", "MISSING_CURRENCY"}:
            unresolved.append("currency_or_unit")
        if canonical in _CURRENCY_REQUIRED_FIELDS and not currency:
            unresolved.append("currency")
        if not basis:
            unresolved.append("consolidation_basis")

    content_consistency = _content_consistency(
        canonical, category, unit, currency, content_profile
    )

    if not canonical and not candidates:
        if content_profile and content_profile.content_shape == "MIXED":
            decision = "CONTENT_MIXED_REVIEW"
            category = "content_type"
            candidates = content_profile.role_candidates
            method = "content_profile"
            reason = "cell types are mixed; inspect the column before mapping"
        else:
            content_field, content_candidates, content_category, content_decision = (
                _content_only_classification(content_profile)
            )
            if content_decision != "UNMAPPED_VISIBLE":
                canonical = content_field
                candidates = content_candidates
                category = content_category
                decision = content_decision
                method = "content_profile"
                reason = (
                    "cell values identify a content role; they do not establish a "
                    "specific financial metric"
                )
                if category == "metadata" and content_consistency == "CONTENT_ONLY":
                    content_consistency = "CORROBORATES"

    if category == "fundamental_metric":
        if content_profile is None:
            unresolved.append("column_content")
            promotion = "NEEDS_CONTENT"
        elif content_consistency == "CONTENT_CONFLICT":
            unresolved.append("content_semantics")
            promotion = "BLOCKED_CONTENT_CONFLICT"
        elif content_consistency == "MIXED_REVIEW":
            unresolved.append("content_review")
            promotion = "CONTENT_REVIEW_REQUIRED"
        elif content_consistency == "EMPTY_CONTENT":
            unresolved.append("content_values")
            promotion = "NEEDS_CONTENT"
        elif unresolved:
            promotion = "NEEDS_METADATA"
        elif content_consistency == "CORROBORATES":
            promotion = "MAPPING_CANDIDATE"
        else:
            promotion = "NEEDS_CONTENT_REVIEW"
    elif category == "market_metric":
        unresolved.append("as_of_time_and_mark_type")
        promotion = "NEEDS_METADATA"
    elif category in {"identity", "context", "metadata"}:
        promotion = "IDENTIFIED_NON_METRIC"
        if content_consistency == "CONTENT_CONFLICT":
            decision = "CONTENT_CONFLICT"
            promotion = "BLOCKED_CONTENT_CONFLICT"
    elif category == "content_type":
        promotion = (
            "CONTENT_REVIEW_REQUIRED"
            if content_consistency == "MIXED_REVIEW"
            else "CONTENT_TYPE_ONLY"
        )
    else:
        promotion = "UNMAPPED_OR_REVIEW"

    if content_consistency == "MIXED_REVIEW" and decision in {
        "IDENTIFIED", "IDENTIFIED_BY_CONTENT", "CONTENT_TYPE_ONLY",
    }:
        decision = "CONTENT_MIXED_REVIEW"
        promotion = "CONTENT_REVIEW_REQUIRED"
        reason = reason + "; sampled cell values contain multiple content types"

    if duplicate:
        decision = "AMBIGUOUS_DUPLICATE"
        promotion = "BLOCKED_DUPLICATE"
        reason = reason + "; header collides with another column after normalization"
    elif not canonical and candidates and decision not in {
        "NEAR_MATCH_REVIEW", "CONTENT_MIXED_REVIEW", "CONTENT_TYPE_ONLY",
    }:
        decision = "AMBIGUOUS"

    return ColumnDiscovery(
        column_index=column_index,
        source_header_exact=header,
        normalized_header=normalized,
        decision=decision,
        canonical_field=canonical,
        candidate_fields=tuple(candidates),
        suggested_fields=tuple(suggestions),
        category=category,
        match_method=method,
        reporting_period=period,
        unit=unit,
        currency=currency,
        scale=scale,
        consolidation_basis=basis,
        promotion_status=promotion,
        unresolved_metadata=tuple(dict.fromkeys(unresolved)),
        reason=reason,
        content_profile=content_profile,
        content_consistency=content_consistency,
    )


def discover_screener_columns(
    headers: Sequence[str],
    sample_rows: Optional[Sequence[object]] = None,
) -> ColumnDiscoveryReport:
    """Classify every header and profile its cell contents when supplied."""

    headers = tuple(str(header or "") for header in headers)
    keys = [
        re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKC", h).casefold())
        for h in headers
    ]
    duplicate_keys = {key for key in keys if keys.count(key) > 1}
    values_by_column = [[] for _ in headers]

    if sample_rows is not None:
        for row in tuple(sample_rows)[:200]:
            if isinstance(row, dict):
                for index, header in enumerate(headers):
                    values_by_column[index].append(row.get(header, ""))
            elif isinstance(row, (list, tuple)):
                for index in range(len(headers)):
                    values_by_column[index].append(
                        row[index] if index < len(row) else ""
                    )
            else:
                for values in values_by_column:
                    values.append("")

    columns = []
    for index, header in enumerate(headers, start=1):
        content_profile = (
            profile_column_values(values_by_column[index - 1])
            if sample_rows is not None
            else None
        )
        columns.append(
            _discover_one_header(
                index,
                header,
                keys[index - 1] in duplicate_keys,
                content_profile,
            )
        )
    return ColumnDiscoveryReport(header_count=len(headers), columns=tuple(columns))


def discover_screener_csv_headers(csv_path: str | Path) -> ColumnDiscoveryReport:
    """Discover headers and cell-content patterns before full CSV ingestion."""

    payload = Path(csv_path).read_bytes()
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Screener CSV must be UTF-8 or UTF-8-SIG") from exc
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        headers = next(reader)
    except StopIteration as exc:
        raise ValueError("Screener CSV has no header row") from exc
    sample_rows = [tuple(row) for _, row in zip(range(200), reader)]
    return discover_screener_columns(headers, sample_rows)


def discover_screener_batch_columns(batch: ScreenerCsvBatch) -> ColumnDiscoveryReport:
    sample_rows = [dict(row.raw_values) for row in batch.rows[:200]]
    return discover_screener_columns(batch.headers, sample_rows)


def infer_field_mappings(
    report: ColumnDiscoveryReport, *, mapping_version: str
) -> Tuple["FieldMapping", ...]:
    """Build explicit-header mappings only when period, unit and basis are present.

    Inferred mappings still create UNVERIFIED candidates only. They do not
    establish source truth or publication eligibility.
    """

    mappings = []
    for column in report.columns:
        if (
            column.decision != "IDENTIFIED"
            or column.category != "fundamental_metric"
            or column.promotion_status != "MAPPING_CANDIDATE"
            or column.content_consistency != "CORROBORATES"
        ):
            continue
        label = _FIELD_LABELS.get(column.canonical_field or "")
        if not label or not column.reporting_period or not column.unit:
            continue
        mappings.append(
            FieldMapping(
                source_header_exact=column.source_header_exact,
                claim=f"{label} for {column.reporting_period}",
                reporting_period=column.reporting_period,
                unit=column.unit,
                currency=column.currency,
                consolidation_basis=column.consolidation_basis or "UNKNOWN",
                parser="percentage" if column.unit == "percent" else "decimal",
                mapping_version=mapping_version,
            )
        )
    return tuple(mappings)


@dataclass(frozen=True)
class FieldMapping:
    """An explicit, reviewed mapping for one exact source header."""

    source_header_exact: str
    claim: str
    reporting_period: str
    unit: str
    currency: Optional[str]
    consolidation_basis: str
    parser: str
    mapping_version: str

    def __post_init__(self) -> None:
        required = {
            "source_header_exact": self.source_header_exact,
            "claim": self.claim,
            "reporting_period": self.reporting_period,
            "unit": self.unit,
            "mapping_version": self.mapping_version,
        }
        missing = [name for name, value in required.items() if not value.strip()]
        if missing:
            raise ValueError(f"mapping fields must not be empty: {missing}")
        if self.parser not in _ALLOWED_PARSERS:
            raise ValueError(f"unsupported parser: {self.parser!r}")
        if self.consolidation_basis not in _ALLOWED_BASES:
            raise ValueError(
                f"unsupported consolidation basis: {self.consolidation_basis!r}"
            )


@dataclass(frozen=True)
class EvidenceCandidate:
    """A source-linked candidate that still requires identity/source review."""

    candidate_id: str
    source_id: str
    source_file: str
    source_sha256: str
    retrieved_at: str
    exported_at: Optional[str]
    source_row: int
    source_header: str
    source_locator: str
    company_name: str
    nse_code: Optional[str]
    bse_code: Optional[str]
    industry: Optional[str]
    claim: str
    claim_kind: str
    raw_value: str
    parsed_value: str
    unit: str
    currency: Optional[str]
    reporting_period: str
    consolidation_basis: str
    mapping_version: str

    def to_dict(self) -> dict:
        return {
            "candidate_id": self.candidate_id,
            "candidate_type": "MB2_EVIDENCE_CANDIDATE",
            "source": {
                "source_id": self.source_id,
                "source_file": self.source_file,
                "source_sha256": self.source_sha256,
                "retrieved_at": self.retrieved_at,
                "exported_at": self.exported_at,
                "row": self.source_row,
                "header": self.source_header,
                "locator": self.source_locator,
            },
            "candidate_entity": {
                "company_name": self.company_name,
                "nse_code": self.nse_code,
                "bse_code": self.bse_code,
                "industry": self.industry,
                "company_id": None,
            },
            "claim": self.claim,
            "claim_kind": "UNVERIFIED",
            "value": {
                "raw": self.raw_value,
                "parsed": self.parsed_value,
                "unit": self.unit,
                "currency": self.currency,
            },
            "reporting_period": self.reporting_period,
            "consolidation_basis": self.consolidation_basis,
            "mapping_version": self.mapping_version,
            "verification_status": "PENDING_SOURCE_AND_IDENTITY_REVIEW",
            "evidence_id": None,
            "evidence_reference_eligible": False,
            "publishable": False,
        }


@dataclass(frozen=True)
class EvidenceCandidateBatch:
    source_id: str
    source_file: str
    source_sha256: str
    mapping_version: str
    candidates: Tuple[EvidenceCandidate, ...]
    warnings: Tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "source_id": self.source_id,
            "source_file": self.source_file,
            "source_sha256": self.source_sha256,
            "mapping_version": self.mapping_version,
            "candidate_count": len(self.candidates),
            "candidates": [candidate.to_dict() for candidate in self.candidates],
            "warnings": list(self.warnings),
            "publishable": False,
        }


def _parse_mapped_value(raw_value: str, parser: str) -> str:
    """Parse an explicitly mapped numeric value without changing its scale.

    Comma grouping and a dot decimal separator are accepted. Percentages are
    retained as percentage points; this function does not divide by 100.
    """

    value = raw_value.strip()
    if parser == "percentage" and value.endswith("%"):
        value = value[:-1].strip()
    if not value:
        raise ValueError("mapped value is empty")

    match = re.fullmatch(r"([+-]?)([0-9][0-9,]*)(?:\.([0-9]+))?", value)
    if not match:
        raise ValueError(f"mapped value is not a supported number: {raw_value!r}")

    sign, integer_part, fraction_part = match.groups()
    if "," in integer_part:
        groups = integer_part.split(",")
        western_grouping = (
            1 <= len(groups[0]) <= 3
            and all(len(group) == 3 for group in groups[1:])
        )
        indian_grouping = (
            1 <= len(groups[0]) <= 2
            and len(groups) >= 3
            and all(len(group) == 2 for group in groups[1:-1])
            and len(groups[-1]) == 3
        )
        if not (western_grouping or indian_grouping):
            raise ValueError(f"ambiguous comma grouping: {raw_value!r}")
        integer_part = "".join(groups)

    normalized = f"{sign}{integer_part}"
    if fraction_part is not None:
        normalized += f".{fraction_part}"
    try:
        number = Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError(f"mapped value is not a decimal: {raw_value!r}") from exc
    if not number.is_finite():
        raise ValueError(f"mapped value is not finite: {raw_value!r}")
    return format(number, "f")


def map_screener_batch_to_candidates(
    batch: ScreenerCsvBatch,
    mappings: Sequence[FieldMapping],
) -> EvidenceCandidateBatch:
    """Create unverified candidate records using exact, caller-supplied mappings.

    The function does not infer units, currencies, periods, basis, issuer IDs or
    claim verification. A malformed nonblank mapped value rejects the batch.
    """

    mappings = tuple(mappings)
    if not mappings:
        raise ValueError("at least one field mapping is required")

    versions = {mapping.mapping_version for mapping in mappings}
    if len(versions) != 1:
        raise ValueError("all field mappings must use one mapping_version")
    mapping_version = next(iter(versions))

    headers = set(batch.headers)
    missing_headers = [
        mapping.source_header_exact
        for mapping in mappings
        if mapping.source_header_exact not in headers
    ]
    if missing_headers:
        raise ValueError(f"mapped headers are missing from CSV: {missing_headers}")

    if len({mapping.source_header_exact for mapping in mappings}) != len(mappings):
        raise ValueError("a source header may only be mapped once per batch")

    candidates = []
    warnings = []
    for row in batch.rows:
        raw_values = dict(row.raw_values)
        for mapping in mappings:
            raw_value = raw_values[mapping.source_header_exact].strip()
            if not raw_value:
                warnings.append(
                    f"row {row.row_number}, header "
                    f"{mapping.source_header_exact!r} is blank; no candidate emitted"
                )
                continue

            try:
                parsed_value = _parse_mapped_value(raw_value, mapping.parser)
            except ValueError as exc:
                raise ValueError(
                    f"cannot map row {row.row_number}, header "
                    f"{mapping.source_header_exact!r}: {exc}"
                ) from exc

            identity = (
                f"{batch.source_sha256}|{row.row_number}|"
                f"{mapping.source_header_exact}|{mapping.mapping_version}"
            )
            candidate_id = "cand_" + hashlib.sha256(
                identity.encode("utf-8")
            ).hexdigest()[:24]
            locator = (
                f"sha256:{batch.source_sha256}#row={row.row_number}"
                f"&header={mapping.source_header_exact}"
            )
            candidates.append(
                EvidenceCandidate(
                    candidate_id=candidate_id,
                    source_id=batch.source_id,
                    source_file=batch.source_file,
                    source_sha256=batch.source_sha256,
                    retrieved_at=batch.ingested_at,
                    exported_at=batch.exported_at,
                    source_row=row.row_number,
                    source_header=mapping.source_header_exact,
                    source_locator=locator,
                    company_name=row.company_name,
                    nse_code=row.nse_code,
                    bse_code=row.bse_code,
                    industry=row.industry,
                    claim=mapping.claim,
                    claim_kind="UNVERIFIED",
                    raw_value=raw_value,
                    parsed_value=parsed_value,
                    unit=mapping.unit,
                    currency=mapping.currency,
                    reporting_period=mapping.reporting_period,
                    consolidation_basis=mapping.consolidation_basis,
                    mapping_version=mapping.mapping_version,
                )
            )

    if not candidates:
        raise ValueError("no mapped nonblank values were available")

    return EvidenceCandidateBatch(
        source_id=batch.source_id,
        source_file=batch.source_file,
        source_sha256=batch.source_sha256,
        mapping_version=mapping_version,
        candidates=tuple(candidates),
        warnings=tuple(warnings),
    )
