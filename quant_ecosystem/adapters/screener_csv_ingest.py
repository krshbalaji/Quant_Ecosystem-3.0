"""Local ingestion for manually exported Screener.in CSV files.

This module stages raw export rows with artifact provenance. It does not fetch
from Screener.in, scrape webpages, infer reporting periods, or turn raw cells
into validated financial evidence.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Tuple


_ROLE_ALIASES = {
    "company": {
        "company", "companyname", "name", "issuer", "issuername",
        "stockname", "securityname", "scripname",
    },
    "nse_code": {
        "nsecode", "nsesymbol", "nseticker", "nsetradingcode",
    },
    "bse_code": {
        "bsecode", "bsesymbol", "bseticker", "bsescrip",
        "bsescripcode",
    },
    "industry": {
        "industry", "industryname", "sector", "sectorname",
        "businesssector",
    },
}


@dataclass(frozen=True)
class ScreenerCsvRow:
    """One raw screen-export row; not yet a canonical MB2 evidence record."""

    row_number: int
    company_name: str
    nse_code: Optional[str]
    bse_code: Optional[str]
    industry: Optional[str]
    raw_values: Tuple[Tuple[str, str], ...]

    def to_dict(self) -> dict:
        return {
            "row_number": self.row_number,
            "company_name": self.company_name,
            "nse_code": self.nse_code,
            "bse_code": self.bse_code,
            "industry": self.industry,
            "raw_values": dict(self.raw_values),
        }


@dataclass(frozen=True)
class ScreenerCsvBatch:
    """Immutable import envelope with source-file and ingestion provenance."""

    source_id: str
    source_file: str
    source_sha256: str
    ingested_at: str
    exported_at: Optional[str]
    headers: Tuple[str, ...]
    rows: Tuple[ScreenerCsvRow, ...]
    warnings: Tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "source_id": self.source_id,
            "source_file": self.source_file,
            "source_sha256": self.source_sha256,
            "ingested_at": self.ingested_at,
            "exported_at": self.exported_at,
            "headers": list(self.headers),
            "rows": [row.to_dict() for row in self.rows],
            "warnings": list(self.warnings),
        }


def _canonical_header(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def _utc_timestamp(value: datetime, field_name: str) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must include a timezone")
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace(
        "+00:00", "Z"
    )


def _resolve_columns(headers: Tuple[str, ...]) -> dict:
    by_header = {_canonical_header(header): header for header in headers}
    roles = {}

    for role, aliases in _ROLE_ALIASES.items():
        matches = [by_header[name] for name in aliases if name in by_header]
        if len(matches) > 1:
            raise ValueError(
                f"ambiguous {role} columns in Screener CSV: {matches}"
            )
        if matches:
            roles[role] = matches[0]

    if "company" not in roles:
        raise ValueError(
            "Screener CSV must contain a Company or Company Name column"
        )
    return roles


def read_screener_csv(
    csv_path: str | Path,
    *,
    source_id: str,
    ingested_at: Optional[datetime] = None,
    exported_at: Optional[datetime] = None,
) -> ScreenerCsvBatch:
    """Read a user-provided CSV without network access or metric inference.

    source_id is required caller-supplied provenance; it does not verify the
    source or establish permission to use its data. Use a synthetic:// source
    identifier for fixtures. exported_at is optional because the file may not
    state its observation time. The function never substitutes file
    modification time or import time for that source timestamp.
    """

    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("source_id must be a non-empty string")

    path = Path(csv_path)
    payload = path.read_bytes()
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Screener CSV must be UTF-8 or UTF-8-SIG") from exc

    reader = csv.DictReader(io.StringIO(text, newline=""))
    if not reader.fieldnames:
        raise ValueError("Screener CSV has no header row")

    headers = tuple(str(header) for header in reader.fieldnames)
    normalized_headers = [_canonical_header(header) for header in headers]
    if any(not header for header in normalized_headers):
        raise ValueError("Screener CSV contains an empty column name")
    if len(set(normalized_headers)) != len(normalized_headers):
        collisions = {
            key: [header for header, normalized in zip(headers, normalized_headers) if normalized == key]
            for key in set(normalized_headers)
            if normalized_headers.count(key) > 1
        }
        raise ValueError(
            "Screener CSV contains duplicate or normalization-colliding headers: "
            f"{collisions}. Inspect the original headers with "
            "discover_screener_columns before importing."
        )

    roles = _resolve_columns(headers)
    ingested_timestamp = _utc_timestamp(
        ingested_at or datetime.now(timezone.utc), "ingested_at"
    )
    exported_timestamp = (
        _utc_timestamp(exported_at, "exported_at") if exported_at else None
    )
    file_hash = hashlib.sha256(payload).hexdigest()

    rows = []
    warnings = []
    nse_rows = {}
    bse_rows = {}
    data_row_number = 1

    for record in reader:
        data_row_number += 1
        if None in record:
            raise ValueError(
                f"Screener CSV row {data_row_number} has more values than headers"
            )

        raw_values = tuple(
            (header, record.get(header) or "") for header in headers
        )
        if not any(value.strip() for _, value in raw_values):
            continue

        values = {header: value.strip() for header, value in raw_values}
        company_name = values.get(roles["company"], "")
        if not company_name:
            raise ValueError(
                f"Screener CSV row {data_row_number} has no company name"
            )

        nse_code = values.get(roles.get("nse_code", ""), "") or None
        bse_code = values.get(roles.get("bse_code", ""), "") or None
        industry = values.get(roles.get("industry", ""), "") or None

        row = ScreenerCsvRow(
            row_number=data_row_number,
            company_name=company_name,
            nse_code=nse_code,
            bse_code=bse_code,
            industry=industry,
            raw_values=raw_values,
        )
        rows.append(row)

        if not nse_code and not bse_code:
            warnings.append(
                f"row {data_row_number} has no NSE or BSE exchange code"
            )
        if nse_code:
            nse_rows.setdefault(nse_code, []).append(data_row_number)
        if bse_code:
            bse_rows.setdefault(bse_code, []).append(data_row_number)

    for code, row_numbers in nse_rows.items():
        if len(row_numbers) > 1:
            warnings.append(
                f"duplicate NSE code {code!r} on rows {row_numbers}"
            )
    for code, row_numbers in bse_rows.items():
        if len(row_numbers) > 1:
            warnings.append(
                f"duplicate BSE code {code!r} on rows {row_numbers}"
            )

    if not rows:
        raise ValueError("Screener CSV contains no company rows")

    return ScreenerCsvBatch(
        source_id=source_id,
        source_file=path.name,
        source_sha256=file_hash,
        ingested_at=ingested_timestamp,
        exported_at=exported_timestamp,
        headers=headers,
        rows=tuple(rows),
        warnings=tuple(warnings),
    )
