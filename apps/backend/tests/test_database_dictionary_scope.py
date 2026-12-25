from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[3]
_DICTIONARY_ROOT = _REPO_ROOT / "docs" / "database" / "dictionary"
_SCOPE_PATH = _DICTIONARY_ROOT / "scope.json"
_SCOPE_SCHEMA_PATH = _DICTIONARY_ROOT / "schema" / "scope-v1.schema.json"
_EMAIL_PLATFORM_TABLES = (
    "email_delivery_intent",
    "email_delivery_attempt",
    "email_provider_event",
    "email_recipient_suppression",
)


def _load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    assert isinstance(value, dict)
    return value


def _entry_count(directory: str) -> int:
    return len(tuple((_DICTIONARY_ROOT / directory).glob("*.json")))


def test_dictionary_scope_matches_declared_scope_schema_contract() -> None:
    scope = _load_json(_SCOPE_PATH)
    schema = _load_json(_SCOPE_SCHEMA_PATH)

    current = scope["current_materialization"]
    completed_stages = current["completed_stages"]

    completed_schema = schema["properties"]["current_materialization"]["properties"][
        "completed_stages"
    ]
    admitted_stages = set(completed_schema["items"]["enum"])

    assert len(completed_stages) == len(set(completed_stages))
    assert set(completed_stages) <= admitted_stages
    assert len(completed_stages) <= completed_schema["maxItems"]

    materialized_rule = next(
        rule
        for rule in schema["allOf"]
        if rule["if"]["properties"]["status"].get("const") == "materialized"
    )
    materialized_stages = materialized_rule["then"]["properties"]["current_materialization"][
        "properties"
    ]["completed_stages"]["const"]

    if scope["status"] == "materialized":
        assert completed_stages == materialized_stages


def test_dictionary_scope_current_counts_match_entry_tree() -> None:
    scope = _load_json(_SCOPE_PATH)
    standalone = scope["current_materialization"]["standalone_entries"]

    tables = _entry_count("tables")
    views = _entry_count("views")
    routines = _entry_count("routines")

    assert standalone["tables"] == tables
    assert standalone["views"] == views
    assert standalone["routines"] == routines
    assert standalone["total"] == tables + views + routines


def test_dictionary_scope_preserves_frozen_cp6_baseline() -> None:
    scope = _load_json(_SCOPE_PATH)
    baseline = scope["expected_baseline"]

    assert baseline == {
        "standalone_entries": {
            "tables": 68,
            "views": 5,
            "routines": 14,
            "total": 87,
        },
        "embedded_objects": {"triggers": 75, "physical_indexes": 95},
        "constraints": {"foreign_keys": 68, "check_constraints": 120},
    }


def test_email_platform_dictionary_entries_are_shared_technical_infrastructure() -> None:
    for table_name in _EMAIL_PLATFORM_TABLES:
        entry = _load_json(_DICTIONARY_ROOT / "tables" / f"{table_name}.json")

        assert entry["classification"]["canonicality"] == "technical"
        assert entry["classification"]["family"] == "email_platform"
        assert entry["semantic_traceability"]["domain_concepts"] == []
        assert entry["semantic_traceability"]["material_facets"] == []
        assert (
            "docs/architecture/email-platform.md"
            in entry["semantic_traceability"]["authority_sources"]
        )
        assert (
            "docs/decisions/ADR-012-email-delivery-platform.md"
            in entry["semantic_traceability"]["authority_sources"]
        )

        # Access/Auth is the first consumer, not the platform owner. Keeping it here records
        # current consumer traceability without collapsing platform ownership into Auth.
        assert entry["semantic_traceability"]["logical_families"] == ["Access/Auth"]


def test_dictionary_object_identity_history_and_proof_sets_match_the_entry_tree() -> None:
    schema = _load_json(_DICTIONARY_ROOT / "schema" / "object-v1.schema.json")
    identity = schema["properties"]["object"]["properties"]
    implementation = schema["properties"]["implementation"]["properties"]
    key_contract = schema["$defs"]["keyConstraint"]["properties"]
    for folder, kind in (("tables", "table"), ("views", "view"), ("routines", "routine")):
        for path in (_DICTIONARY_ROOT / folder).glob("*.json"):
            entry = _load_json(path)
            obj = entry["object"]
            assert obj["type"] == kind, path
            assert obj["name"] == path.stem, path
            assert obj["key"] == f"{kind}:dante.{path.stem}", path
            for key in ("key", "name"):
                assert re.fullmatch(identity[key]["pattern"], obj[key]), path
            impl = entry["implementation"]
            assert impl.keys() <= implementation.keys(), path
            for key in ("introducing_stage", "runtime_acl_stage"):
                assert re.fullmatch(implementation[key]["pattern"], impl[key]), path
            if "migration" in impl:
                filename = impl["migration"]
                assert re.fullmatch(implementation["migration"]["pattern"], filename), path
                assert filename.startswith(impl["alembic_revision"] + "_"), path
                assert (_REPO_ROOT / "apps/backend/migrations/versions" / filename).is_file()
            for constraint in entry["structure"]["unique_constraints"]:
                assert constraint.keys() <= key_contract.keys(), path
                if "validated" in constraint:
                    assert constraint["validated"] is True, path
            proofs = entry["proof"]["obligations"]
            assert len(proofs) == len(set(proofs)), path

    key_pattern = re.compile(identity["key"]["pattern"])
    assert key_pattern.fullmatch("routine:dante._transition_self_session")
    for invalid in (
        "table:dante._private",
        "view:dante._private",
        "routine:dante.__private",
        "routine:dante._",
        "routine:public._private",
        "routine:dante.1private",
    ):
        assert not key_pattern.fullmatch(invalid)
    for field in ("introducing_stage", "runtime_acl_stage"):
        pattern = re.compile(implementation[field]["pattern"])
        assert not pattern.fullmatch("Phase 2")
        assert not pattern.fullmatch("M5-Z/Q")


def test_dictionary_stage_patterns_accept_declared_history_without_arbitrary_versions() -> None:
    schema = _load_json(_DICTIONARY_ROOT / "schema" / "object-v1.schema.json")
    stages = _load_json(_SCOPE_PATH)["current_materialization"]["completed_stages"]
    contract = schema["properties"]["implementation"]["properties"]
    for field in ("introducing_stage", "runtime_acl_stage"):
        pattern = re.compile(contract[field]["pattern"])
        assert [s for s in stages if not pattern.fullmatch(s)] == []
        assert not pattern.fullmatch("AI-1.4")
        assert not pattern.fullmatch("AI-1x3")
