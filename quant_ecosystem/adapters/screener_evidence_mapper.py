"""Map explicitly configured CSV fields to unverified MB2 evidence candidates.

Candidates are staging records only. They are not mb2.evidence-ref.v1 records,
have no canonical company_id, and cannot be scored or published.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Optional, Sequence, Tuple

from .screener_csv_ingest import ScreenerCsvBatch


_ALLOWED_PARSERS = {"decimal", "percentage"}
_ALLOWED_BASES = {"STANDALONE", "CONSOLIDATED", "UNKNOWN"}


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
