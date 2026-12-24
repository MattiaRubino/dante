"""Local exclusion at personal writes, model planning and provider dispatch.

This recognizes a subset of explicit disclosures only. The guard does not
retain excerpts, labels or normalized text. Absence of a match is
never authorization for a new data family.
"""

import re
from unicodedata import category, normalize

from dante.modules.intelligence.contracts.model_access import ConversationExchange

# Screen the whole input, including reported speech, negative statements,
# hypotheticals and mixed requests. This is a refusal filter, never a parser
# for personal facts or a source of authorization.
_CONDITION = (
    r"celiac(?:[oaie]|h[ei])?|coeliac|diabetic[oaie]?|diabetich[ei]|"
    r"allergic[oaie]?|allergich[ei]|intollerant[ei]|sieropositiv[oaie]|"
    r"lactose intolerant|gluten intolerant|hiv positive"
)
_NOUN = (
    r"celiachia|diabete|asma|epilessia|sclerosi multipla|morbo di|depressione|hiv|"
    r"allergi[ae]|intolleranz[ae]"
)
_DISCLOSURE = re.compile(
    r"\b(?:"
    r"(?:sono|sei|siamo|[èé]|ero|era|sarei|fossi|fosse|sia|essere|"
    r"he is|she is|i am|i'm|i was|i were|my child is|isn't|wasn't|were|is|am) "
    r"(?:(?:più|ancora|forse|anche|gravemente|fortemente|molto|not|no longer|still|also|severely|highly|very|un[ao]?|a) ){0,3}"
    rf"(?:{_CONDITION})|"
    r"(?:mi hanno diagnosticato|mi [eè] stat[oa] diagnosticat[oa]|(?:la )?mia diagnosi|"
    r"(?:le )?mie allergie|ho una diagnosi)|"
    r"(?:(?:ho|ha|hai|hanno|avevo|aveva|avessi|abbia|il mio|la mia|soffro di|soffre di) "
    r"(?:(?:più|ancora|anche|forse) )?(?:il |la |le |l' ?|un' ?|una )?|soffr[oe] d' ?)"
    rf"(?:{_NOUN})|"
    r"(?:i have|i've got|she has|he has|i had|i don't have|i do not have|i no longer have|i might have|i may have) "
    r"(?:an? )?(?:co?eliac(?: disease)?|diabetes|asthma|epilepsy|multiple sclerosis|"
    r"depression|hiv|allerg(?:y|ies)|intolerance)|"
    r"(?:diagnosed with|my diagnosis|my allergies|my medication|my medical history|my medical records)"
    r")\b"
)


def normalized(value: str) -> str:
    folded = "".join(ch for ch in normalize("NFKC", value.casefold()) if category(ch) != "Cf")
    return " ".join(folded.replace("\u2019", "'").split())


def excluded(value: str | None) -> bool:
    return bool(value and _DISCLOSURE.search(normalized(value)))


def excluded_context(text: str, history: tuple[ConversationExchange, ...]) -> bool:
    return excluded(text) or any(excluded(p.user) or excluded(p.assistant) for p in history)
