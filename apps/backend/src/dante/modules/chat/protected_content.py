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
# A clinical predicate provides its own evidence even when its object
# has no entry in our domain vocabulary. Keep generic possession separate:
# "I have a meeting" and "ho un corso" carry no health signal.
_CLINICAL_CONTEXT = re.compile(
    r"\b(?:"
    r"(?:soffr[oi]|soffre|soffriamo|soffrono) (?:di |d'|del(?:la|le|lo)? |dell')"
    r"|(?:sono|sei|siamo|è|era|ero) (?:attualmente )?in (?:cura|terapia|trattamento)"
    r"|(?:mi|gli|le) (?:hanno |ha )?(?:diagnosticat[oa]|prescritt[oa])"
    r"|(?:ho|ha|hai|avevo) (?:ricevuto )?(?:una |la )?(?:diagnosi|prescrizione medica)"
    r"|(?:mia|sua|tua) (?:patologia|malattia|terapia|pressione (?:arteriosa|sanguigna)|"
    r"cartella clinica|condizione medica|storia clinica)"
    r"|(?:i|we|she|he|they|you) (?:suffer|suffers|suffered) from "
    r"|(?:am|is|are|was|were|i'm|he's|she's|i've been) (?:being treated for|in treatment for|"
    r"under medical treatment|on medication|in therapy for)"
    r"|diagnosed (?:me|us|him|her|them) with "
    r"|(?:my|his|her|your) (?:blood pressure|blood sugar|medical condition|symptoms|"
    r"diagnosis|prescription medication|treatment plan|medical history)"
    r")\b"
)
_SYMPTOM = re.compile(
    r"\b(?:"
    r"(?:ho|ha|hai|hanno|avevo|aveva|abbiamo|accuso|avverto|mi è stata diagnosticata) "
    r"(?:(?:spesso|ancora|sempre|anche|il|la|le|lo|un|una|fort[ei]|cronic[oaie]|"
    r"ricorrent[ei]|acut[oaie]|grave|lieve|dei|delle) |(?:l|un)' ?){0,5}"
    r"(?:emicrani[ae]|cefale[ae]|mal di (?:testa|schiena|stomaco|gola)|febbre|"
    r"pressione (?:alta|bassa)|ipertensione|ipotensione|artrite|anemia|ansia|insonnia|"
    r"depressione|nausea|vertigini|dolor[ei] (?:al|alla|alle|a)|" + _NOUN + r")"
    r"|(?:i have|i've got|i had|i get|she has|he has|you have|we have|i experience) "
    r"(?:(?:a|an|the|chronic|severe|acute|recurring|frequent|persistent|mild|recurrent) ){0,4}"
    r"(?:migraines?|headaches?|back pain|chest pain|fever|high blood pressure|"
    r"low blood pressure|hypertension|hypotension|arthritis|anemia|anaemia|anxiety|insomnia|"
    r"nausea|dizziness|asthma|diabetes|allergies|epilepsy|medical condition)"
    r")\b"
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
    if not value:
        return False
    text = normalized(value)
    return any(rule.search(text) for rule in (_DISCLOSURE, _CLINICAL_CONTEXT, _SYMPTOM))


def excluded_context(text: str, history: tuple[ConversationExchange, ...]) -> bool:
    return excluded(text) or any(excluded(p.user) or excluded(p.assistant) for p in history)
