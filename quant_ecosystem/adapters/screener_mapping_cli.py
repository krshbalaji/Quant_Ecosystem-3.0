"""Command-line report for content-based CSV column discovery.

The command stages no evidence and never prints source cell values.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from .screener_csv_ingest import read_screener_csv
from .screener_evidence_mapper import (
    discover_screener_batch_columns,
    infer_field_mappings,
)


def build_discovery_payload(
    csv_path: str | Path,
    *,
    source_id: str,
    mapping_version: str = "discovery-only-unapproved",
) -> dict:
    """Read a CSV and return a redacted, discovery-only mapping report."""

    batch = read_screener_csv(csv_path, source_id=source_id)
    report = discover_screener_batch_columns(batch)
    report_dict = report.to_dict()
    mapping_candidates = infer_field_mappings(
        report,
        mapping_version=mapping_version,
    )
    summary_keys = (
        "header_count",
        "identified_count",
        "content_type_only_count",
        "content_conflict_count",
        "ambiguous_count",
        "unmapped_count",
        "needs_metadata_count",
        "all_headers_represented",
    )
    return {
        "report_type": "MB2_COLUMN_DISCOVERY_ONLY",
        "source": {
            "source_id": batch.source_id,
            "source_file": batch.source_file,
            "source_sha256": batch.source_sha256,
            "ingested_at": batch.ingested_at,
            "exported_at": batch.exported_at,
            "row_count": len(batch.rows),
            "warning_count": len(batch.warnings),
        },
        "summary": {key: report_dict[key] for key in summary_keys},
        "columns": report_dict["columns"],
        "inferred_mapping_candidates": [
            {
                "source_header_exact": mapping.source_header_exact,
                "claim": mapping.claim,
                "reporting_period": mapping.reporting_period,
                "unit": mapping.unit,
                "currency": mapping.currency,
                "consolidation_basis": mapping.consolidation_basis,
                "parser": mapping.parser,
                "mapping_version": mapping.mapping_version,
                "status": "UNVERIFIED_REVIEW_REQUIRED",
            }
            for mapping in mapping_candidates
        ],
        "raw_cell_values_included": False,
        "automatic_mapping_applied": False,
        "evidence_records_created": 0,
        "publishable": False,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Profile CSV column contents and report unverified mapping "
            "candidates. No cell values or evidence records are output."
        )
    )
    parser.add_argument("--csv", required=True, help="Path to a UTF-8 CSV file")
    parser.add_argument(
        "--source-id",
        required=True,
        help="Caller-supplied source label, e.g. synthetic://mb2-fixture",
    )
    parser.add_argument(
        "--mapping-version",
        default="discovery-only-unapproved",
        help="Label for this discovery report; it does not approve mappings",
    )
    parser.add_argument(
        "--output",
        help="Optional JSON report path; stdout is used when omitted",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        payload = build_discovery_payload(
            args.csv,
            source_id=args.source_id,
            mapping_version=args.mapping_version,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        try:
            Path(args.output).write_text(rendered, encoding="utf-8")
        except OSError as exc:
            parser.error(f"cannot write output report: {exc}")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
