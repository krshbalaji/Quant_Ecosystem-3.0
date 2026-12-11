"""Read-only validation for the versioned MB2/GOW JSON Schema contracts.

Validation checks payload shape only. Identity resolution, evidence verification,
freshness policy and cross-record promotion gates remain separate responsibilities.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional, Tuple


_SCHEMA_FILES = {
    "mb2.opportunity.v1": "mb2_opportunity_v1.schema.json",
    "mb2.evidence-ref.v1": "mb2_evidence_ref_v1.schema.json",
    "gow.market-assessment.v1": "gow_market_assessment_v1.schema.json",
    "gow.feedback.v1": "gow_feedback_v1.schema.json",
}
_SCHEMA_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class ContractValidationIssue:
    """A schema failure path and rule, without echoing source cell values."""

    instance_path: Tuple[str, ...]
    rule: str
    expected: Optional[str] = None
    missing_properties: Tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "instance_path": list(self.instance_path),
            "rule": self.rule,
            "expected": self.expected,
            "missing_properties": list(self.missing_properties),
        }


class ContractValidationError(ValueError):
    """Raised by assert_valid_contract when a payload fails its schema."""

    def __init__(
        self,
        contract_name: str,
        issues: Tuple[ContractValidationIssue, ...],
    ) -> None:
        self.contract_name = contract_name
        self.issues = issues
        super().__init__(
            f"{contract_name} failed schema validation "
            f"with {len(issues)} issue(s)"
        )


def get_contract_names() -> Tuple[str, ...]:
    """Return the supported schema names in stable order."""

    return tuple(sorted(_SCHEMA_FILES))


@lru_cache(maxsize=len(_SCHEMA_FILES))
def _compiled_validator(contract_name: str):
    if contract_name not in _SCHEMA_FILES:
        raise ValueError(
            f"unsupported contract {contract_name!r}; "
            f"supported: {', '.join(get_contract_names())}"
        )
    try:
        import jsonschema
    except ImportError as exc:
        raise RuntimeError(
            "JSON Schema validation requires jsonschema>=4.21,<5; "
            "install requirements-contracts.txt"
        ) from exc

    schema_path = _SCHEMA_DIR / _SCHEMA_FILES[contract_name]
    with schema_path.open("r", encoding="utf-8") as schema_file:
        schema = json.load(schema_file)

    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(
        schema,
        format_checker=jsonschema.FormatChecker(),
    )


def get_schema(contract_name: str) -> dict:
    """Return a copy of a supported schema without exposing cached state."""

    return copy.deepcopy(_compiled_validator(contract_name).schema)


def validate_contract(
    contract_name: str,
    payload: Any,
) -> Tuple[ContractValidationIssue, ...]:
    """Return structural validation issues; an empty tuple means the schema passed."""

    validator = _compiled_validator(contract_name)
    errors = sorted(
        validator.iter_errors(payload),
        key=lambda error: (
            tuple(str(part) for part in error.absolute_path),
            str(error.validator or ""),
        ),
    )
    issues = []
    for error in errors:
        rule = str(error.validator or "schema")
        missing = ()
        expected = None
        if rule == "required":
            missing = tuple(
                str(name)
                for name in error.validator_value
                if not isinstance(error.instance, dict)
                or name not in error.instance
            )
        elif rule in {"type", "enum", "const", "format", "minimum", "maximum",
                      "minLength", "maxLength", "minItems", "maxItems", "pattern"}:
            expected = repr(error.validator_value)
        issues.append(
            ContractValidationIssue(
                instance_path=tuple(str(part) for part in error.absolute_path),
                rule=rule,
                expected=expected,
                missing_properties=missing,
            )
        )
    return tuple(issues)


def assert_valid_contract(contract_name: str, payload: Any) -> None:
    """Raise a value error when a payload does not satisfy its contract schema."""

    issues = validate_contract(contract_name, payload)
    if issues:
        raise ContractValidationError(contract_name, issues)
