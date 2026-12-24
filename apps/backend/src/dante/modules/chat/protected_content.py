"""Local exclusion at personal writes, model planning and provider dispatch.

This recognizes a subset of explicit disclosures only. The guard does not
retain excerpts, labels or normalized text. Absence of a match is
never authorization for a new data family.
"""

import re
from unicodedata import category, normalize

from dante.modules.intelligence.contracts.model_access import ConversationExchange

# Match explicit disclosures even inside quotes, examples, requests to save
# a preference or a second clause. No need to decide whose condition it is.
_DISCLOSURE = re.compile(
    r"\b(?:"
    r"(?:sono|sei|siamo|[èé]|he is|she is|i am|i'm|my child is) "
    r"(?:(?:un[ao]?|a) )?(?:celiac[oa]|celiach[ie]|celiaci|coeliac|celiac|"
    r"diabetic[oa]?|allergic[oa]?|intollerante|sieropositiv[oa]|"
    r"lactose intolerant|gluten intolerant|hiv positive)|"
    r"(?:mi hanno diagnosticato|mi [eè] stat[oa] diagnosticat[oa]|(?:la )?mia diagnosi|"
    r"(?:le )?mie allergie|ho una diagnosi)|"
    r"(?:ho|ha|hai|hanno|il mio|la mia|soffro di) (?:il |la |l' ?|un' ?|una )?"
    r"(?:celiachia|diabete|asma|epilessia|sclerosi multipla|morbo di|depressione|hiv|allergia|intolleranza)|"
    r"(?:i have|i've got|she has|he has) (?:an? )?"
    r"(?:co?eliac(?: disease)?|diabetes|asthma|epilepsy|multiple sclerosis|depression|hiv|allergy|intolerance)|"
    r"(?:diagnosed with|my diagnosis|my allergies|my medication|my medical history|my medical records)"
    r")\b"
)


def excluded(value: str | None) -> bool:
    if not value:
        return False
    folded = "".join(ch for ch in normalize("NFKC", value.casefold()) if category(ch) != "Cf")
    return _DISCLOSURE.search(" ".join(folded.replace("\u2019", "'").split())) is not None


def excluded_context(text: str, history: tuple[ConversationExchange, ...]) -> bool:
    return excluded(text) or any(excluded(p.user) or excluded(p.assistant) for p in history)
