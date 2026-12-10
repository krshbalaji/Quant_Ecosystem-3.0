"""Validation-only CLI for completed MB2 column mapping review templates.

This tool never applies mappings, creates evidence records, or publishes data.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Sequence


_TEMPLATE_TYPE = "MB2_COLUMN_MAPPING_REVIEW"
_ALLOWED_DECISIONS = {"PENDING", "APPROVE", "REVISE", "NON_METRIC", "DEFER"}
_APPROVAL_DECISIONS = {"APPROVE", "REVISE"}
_METADATA_REVIEW_FIELDS = {
    "reporting_period": "approved_reporting_period",
    "unit": "approved_unit",
    "currency": "approved_currency",
    "consolidation_basis": "approved_consolidation_basis",
}


def _non_empty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _utc_timestamp(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None and parsed.utcoffset().total_seconds() == 0


def validate_review_template(template: object) -> dict:
    """Validate review structure and completeness without approving its content."""

    errors = []
    if not isinstance(template, dict):
        return {
            "report_type": "MB2_COLUMN_MAPPING_REVIEW_VALIDATION",
            "schema_valid": False,
            "review_complete": False,
            "column_count": 0,
            "pending_count": 0,
            "decision_counts": {},
            "errors": ["template must be a JSON object"],
            "runtime_mapping_applied": False,
            "evidence_records_created": 0,
            "publishable": False,
            "raw_cell_values_included": False,
        }

    if template.get("template_type") != _TEMPLATE_TYPE:
        errors.append("template_type must be MB2_COLUMN_MAPPING_REVIEW")
    if template.get("template_version") != "1":
        errors.append("template_version must be 1")
    if not _non_empty_string(template.get("mapping_version")):
        errors.append("mapping_version must be a non-empty string")

    source = template.get("source")
    if not isinstance(source, dict) or not _non_empty_string(source.get("source_id")):
        errors.append("source.source_id must be a non-empty string")

    required_false_flags = (
        "raw_cell_values_included",
        "automatic_mapping_applied",
        "runtime_mapping",
        "publishable",
    )
    for key in required_false_flags:
        if template.get(key) is not False:
            errors.append(f"{key} must be false")
    evidence_count = template.get("evidence_records_created")
    if type(evidence_count) is not int or evidence_count != 0:
        errors.append("evidence_records_created must be integer 0")

    columns = template.get("columns")
    if not isinstance(columns, list):
        errors.append("columns must be an array")
        columns = []
    elif not columns:
        errors.append("columns must contain at least one item")

    indexes = set()
    headers = set()
    pending_count = 0
    decision_counts = {decision: 0 for decision in sorted(_ALLOWED_DECISIONS)}

    for position, column in enumerate(columns):
        prefix = f"columns[{position}]"
        if not isinstance(column, dict):
            errors.append(f"{prefix} must be an object")
            continue

        index = column.get("column_index")
        if not isinstance(index, int) or isinstance(index, bool) or index < 1:
            errors.append(f"{prefix}.column_index must be a positive integer")
        elif index in indexes:
            errors.append(f"{prefix}.column_index is duplicated")
        else:
            indexes.add(index)

        header = column.get("source_header_exact")
        if not _non_empty_string(header):
            errors.append(f"{prefix}.source_header_exact must be a non-empty string")
        elif header in headers:
            errors.append(f"{prefix}.source_header_exact is duplicated")
        else:
            headers.add(header)

        if not isinstance(column.get("discovery"), dict):
            errors.append(f"{prefix}.discovery must be an object")
        if not isinstance(column.get("proposed_mapping"), dict):
            errors.append(f"{prefix}.proposed_mapping must be an object")

        review = column.get("review")
        if not isinstance(review, dict):
            errors.append(f"{prefix}.review must be an object")
            continue

        decision = review.get("decision")
        if not isinstance(decision, str) or decision not in _ALLOWED_DECISIONS:
            errors.append(f"{prefix}.review.decision is unsupported")
            continue
        decision_counts[decision] += 1
        if decision == "PENDING":
            pending_count += 1
            continue

        if not _non_empty_string(review.get("reviewer_id")):
            errors.append(f"{prefix}.review.reviewer_id is required for a final decision")
        if not _utc_timestamp(review.get("reviewed_at")):
            errors.append(f"{prefix}.review.reviewed_at must be an ISO-8601 UTC timestamp")
        if not _non_empty_string(review.get("rationale")):
            errors.append(f"{prefix}.review.rationale is required for a final decision")

        approved_field = review.get("approved_canonical_field")
        if decision in _APPROVAL_DECISIONS and not _non_empty_string(approved_field):
            errors.append(f"{prefix}.review.approved_canonical_field is required")
        if decision in {"NON_METRIC", "DEFER"} and approved_field is not None:
            errors.append(f"{prefix}.review.approved_canonical_field must be null for {decision}")

        if decision in _APPROVAL_DECISIONS:
            discovery = column.get("discovery")
            unresolved = discovery.get("unresolved_metadata", []) if isinstance(discovery, dict) else []
            if not isinstance(unresolved, list):
                errors.append(f"{prefix}.discovery.unresolved_metadata must be an array")
                unresolved = []
            for requirement, review_field in _METADATA_REVIEW_FIELDS.items():
                if requirement in unresolved and not _non_empty_string(review.get(review_field)):
                    errors.append(f"{prefix}.review.{review_field} is required to resolve {requirement}")
            if "currency_or_unit" in unresolved:
                if not (
                    _non_empty_string(review.get("approved_currency"))
                    and _non_empty_string(review.get("approved_unit"))
                ):
                    errors.append(
                        f"{prefix}.review must provide approved_currency and approved_unit "
                        "to resolve currency_or_unit"
                    )

    schema_valid = not errors
    review_complete = schema_valid and pending_count == 0 and len(columns) > 0
    return {
        "report_type": "MB2_COLUMN_MAPPING_REVIEW_VALIDATION",
        "schema_valid": schema_valid,
        "review_complete": review_complete,
        "column_count": len(columns),
        "pending_count": pending_count,
        "decision_counts": decision_counts,
        "errors": errors,
        "runtime_mapping_applied": False,
        "evidence_records_created": 0,
        "publishable": False,
        "raw_cell_values_included": False,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check a mapping review template's structure and completion only. "
            "This command never applies or publishes mappings."
        )
    )
    parser.add_argument("--template", required=True, help="Path to a JSON review template")
    parser.add_argument(
        "--require-complete",
        action="store_true",
        help="Return a non-zero exit code while any column decision is PENDING",
    )
    parser.add_argument("--output", help="Optional JSON validation report path")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        template = json.loads(Path(args.template).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        parser.error(f"cannot read review template: {exc}")

    report = validate_review_template(template)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        try:
            Path(args.output).write_text(rendered, encoding="utf-8")
        except OSError as exc:
            parser.error(f"cannot write validation report: {exc}")
    else:
        sys.stdout.write(rendered)

    if not report["schema_valid"]:
        return 1
    if args.require_complete and not report["review_complete"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
