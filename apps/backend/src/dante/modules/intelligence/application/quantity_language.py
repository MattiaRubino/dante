"""Evidence about the role of one direct scalar, independent of its value and unit."""

import re
from enum import StrEnum


class Role(StrEnum):
    LEVEL = "level"
    READING = "reading"
    CHANGE = "change"
    UNSPECIFIED = "unspecified"


_NOW = r"(?:ora|adesso|attualmente|now|currently|right now)"
_LEVEL = re.compile(
    r"(?:(?:io )?(?:sono (?:a|arrivat[oa] a)|peso|ho in totale|ho raggiunto)|"
    r"(?:il )?(?:mio )?(?:(?:nuovo |attuale )?(?:valore|totale|saldo|livello)(?: attuale)?) (?:è|e'|ammonta a)|"
    r"(?:i am|i'm) (?:now |currently )?at|i (?:now |currently )?(?:weigh|have a total of|(?:have )?reached)|"
    r"(?:(?:my|the) )?(?:(?:current|new) )?(?:value|total|balance|level) is)"
)
_READING = re.compile(
    r"(?:(?:il )?(?:mio )?(?:contatore|contachilometri|misuratore|display) (?:segna|indica|mostra)|"
    r"(?:la )?(?:nuova |ultima )?lettura(?: attuale| del contatore)? (?:è|e')|"
    r"(?:(?:my|the) )?(?:(?:meter|counter|odometer|display) (?:reads|shows|indicates)|"
    r"(?:(?:new|current|latest) )?(?:meter )?reading is))"
)
_CHANGE = re.compile(
    r"(?:altr[aeio]|another|more|in pi[ùu]|extra|"
    r"(?:io )?ho aggiunto|i(?: have|'ve)? added|"
    r"(?:il )?(?:totale|valore|saldo) (?:è aumentato|è cresciuto) di|"
    r"(?:my |the )?(?:total|value|balance) (?:increased|grew|went up) by)"
)
_REPORTING = re.compile(
    r"(?:misurat[oa]|rilevat[oa]|registrat[oa]|segnat[oa]|annotat[oa]|osservat[oa]|"
    r"calcolato|contato|ottenuto|measured|recorded|observed|logged|noted|counted|calculated|saw|have|got)"
)
# A literal and first-person subject alone do not prove an action occurred.
_COMPLETED = re.compile(
    r"(?:[^\W\d_]+(?:ed|[aiu]to|s[oa]|tt[oa])|ran|read|wrote|did|made|swam|rode|spent|took)"
)


def scalar_role(prefix: str, *, action: str | None) -> Role | None:
    """The caller must validate the exact literal, source and any action span.

    A verb of observation gives no distinction between a change and a level.
    Standalone state and instrument statements must consume the entire prefix.
    """
    clean = " ".join(prefix.casefold().replace("\u2019", "'").split())
    clean = re.sub(rf"^{_NOW},? ", "", clean)
    clean = re.sub(rf" {_NOW}$", "", clean)
    if _READING.fullmatch(clean):
        return Role.READING
    if _LEVEL.fullmatch(clean):
        return Role.LEVEL
    if clean in {"ho", "io ho", "i have"}:
        return Role.UNSPECIFIED
    verb = action.casefold() if action else ""
    if verb in {"stimato", "ipotizzato", "previsto", "estimated", "assumed", "predicted"}:
        return None
    if _CHANGE.fullmatch(clean) or (action and _CHANGE.fullmatch(clean.split(" ")[-1])):
        return Role.CHANGE
    if not action:
        return None
    perfect = clean.startswith(("i have ", "i've "))
    if _REPORTING.fullmatch(verb) or not (perfect or _COMPLETED.fullmatch(verb)):
        return Role.UNSPECIFIED
    return Role.CHANGE
