"""Versioned linguistic contracts from C07-02, H07 and C09-02. No provider tools."""

import json
from enum import StrEnum
from typing import Any

from dante.modules.intelligence.contracts.model_access import StructuredOutputContract


class Profile(StrEnum):
    AVAILABILITY = "availability_watch_v1"
    MOVE = "single_move_interpretation_v1"
    MEMORY = "memory_claim_v1"


class CalendarProfile(StrEnum):
    """The legacy calendar subject has no authority over segmented claims."""

    TITLE = "calendar_title_v1"


type HomeProfile = Profile | CalendarProfile
HOME_PROFILES: tuple[HomeProfile, ...] = (*Profile, *CalendarProfile)


def home_profile(purpose: str) -> HomeProfile | None:
    return next((profile for profile in HOME_PROFILES if profile.value == purpose), None)


TITLE = StructuredOutputContract(
    CalendarProfile.TITLE,
    '{"type":"object","additionalProperties":false,"properties":{'
    '"operation":{"type":"string","enum":["activity","event","move","unresolved"]},'
    '"title":{"type":"string","maxLength":160}},"required":["operation","title"]}',
)


AVAILABILITY = StructuredOutputContract(
    Profile.AVAILABILITY,
    '{"type":"object","additionalProperties":false,"properties":{"profile":{"type":"string","enum":["availability_watch_v1"]},"parts":{"type":"array","items":{"type":"object","additionalProperties":false,"properties":{"segment":{"type":"string"},"quote":{"type":"string"},"role":{"type":"string","enum":["ask","day","window_start","window_end","duration","continuous","when_absent","recheck","publish","at_most_one","private_panel","before","forbid_move","reported","hypothetical","other","unresolved"]},"applies_to":{"type":"string","enum":["query","watch","both","neither","unresolved"]}},"required":["segment","quote","role","applies_to"]}}},"required":["profile","parts"]}',
)
MOVE = StructuredOutputContract(
    Profile.MOVE,
    '{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object","additionalProperties":false,"required":["profile","parts"],"properties":{"profile":{"const":"single_move_interpretation_v1"},"parts":{"type":"array","minItems":1,"items":{"type":"object","additionalProperties":false,"required":["segment","quote","role","applies_to"],"properties":{"segment":{"type":"string","minLength":1},"quote":{"type":"string","minLength":1},"role":{"enum":["move","target","one_occurrence","new_start","only_if_free","panel_after_success","protect_series","preview_only","reported","other","unresolved"]},"applies_to":{"enum":["change","followup","both","neither","unresolved"]}}}}}}',
)
MEMORY = StructuredOutputContract(
    Profile.MEMORY,
    '{"type":"object","additionalProperties":false,"properties":{"profile":{"const":"memory_claim_v1"},"claims":{"type":"array","items":{"type":"object","additionalProperties":false,"properties":{"local":{"type":"string","minLength":1},"kind":{"type":"string","enum":["preference","episode","observation","control","unresolved"]},"act":{"type":"string","enum":["remember","declare","correct","retract","restrict","report","hypothetical","unresolved"]},"anchors":{"type":"array","items":{"type":"object","additionalProperties":false,"properties":{"segment":{"type":"string","minLength":1},"quote":{"type":"string","minLength":1},"role":{"type":"string","enum":["directive","target","subject","attitude","duration","period","validity","condition","negation","value","exception","source_mode","scope","unresolved"]}},"required":["segment","quote","role"]},"minItems":1}},"required":["local","kind","act","anchors"]}},"links":{"type":"array","items":{"type":"object","additionalProperties":false,"properties":{"from":{"type":"string","minLength":1},"to":{"type":"string","minLength":1},"relation":{"type":"string","enum":["exception_to","corrects","refers_to","restricts","unresolved"]}},"required":["from","to","relation"]}}},"required":["profile","claims","links"]}',
)


def profile_validator(profile: HomeProfile) -> str:
    if profile is CalendarProfile.TITLE:
        return "whole-calendar-subject-v2"
    return {
        Profile.MEMORY: "linked-anchors-v8",
        Profile.AVAILABILITY: "anchors-v10",
        Profile.MOVE: "anchors-v4",
    }[profile]


def contract(profile: HomeProfile) -> StructuredOutputContract:
    match profile:
        case CalendarProfile.TITLE:
            return TITLE
        case Profile.AVAILABILITY:
            return AVAILABILITY
        case Profile.MOVE:
            return MOVE
        case Profile.MEMORY:
            return MEMORY
    raise ValueError("unavailable_profile")


def response_format(profile: HomeProfile) -> dict[str, Any]:
    """Strict Responses schema. Keep the independent domain validator authoritative."""
    schema = json.loads(contract(profile).schema_json)
    schema.pop("$schema", None)

    def visit(node: dict[str, Any]) -> None:
        if "const" in node:
            node["enum"] = [node.pop("const")]
        if "enum" in node:
            node.setdefault("type", "string")
        for child in node.get("properties", {}).values():
            visit(child)
        if "items" in node:
            visit(node["items"])

    visit(schema)
    return {"type": "json_schema", "name": profile.value, "strict": True, "schema": schema}
