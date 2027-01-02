"""Local exclusion at personal writes, model planning and provider dispatch.

This recognizes a subset of explicit disclosures only. The guard does not
retain excerpts, labels or normalized text. Absence of a match is
never authorization for a new data family.
"""

import re
from enum import IntFlag
from unicodedata import category, normalize

from dante.modules.intelligence.contracts.model_access import ConversationExchange
from dante.platform.credential_material import credential_material

from .contracts import problem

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
    r"(?:soffr[oi]|soffre|soffriamo|soffrono|soffrire|soffrendo) "
    r"(?:di |d'|del(?:la|le|lo)? |dell')"
    r"|(?:sono|sei|siamo|è|era|ero) (?:attualmente )?in (?:cura|terapia|trattamento)"
    r"|(?:mi|gli|le) (?:hanno |ha )?(?:diagnosticat[oa]|prescritt[oa])"
    r"|(?:ho|ha|hai|avevo) (?:ricevuto )?(?:una |la )?(?:diagnosi|prescrizione medica)"
    r"|(?:mia|sua|tua) (?:patologia|malattia|terapia|pressione (?:arteriosa|sanguigna)|"
    r"cartella clinica|condizione medica|storia clinica)"
    r"|(?:i|we|she|he|they|you) (?:(?:may|might|could|do|does|did|don't|doesn't|didn't) )?"
    r"(?:not |no longer )?(?:suffers?|suffered|(?:am |is |are |be )?suffering) from "
    r"|(?:am|is|are|was|were|i'm|he's|she's|i've been) (?:being treated for|in treatment for|"
    r"under medical treatment|on medication|in therapy for)"
    r"|diagnosed (?:me|us|him|her|them) with "
    r"|(?:my|his|her|your) (?:blood pressure|blood sugar|medical condition|symptoms|"
    r"diagnosis|prescription medication|treatment plan|medical history)"
    r")\b"
)
# Routing evidence only. A suspected health disclosure must not be used
# as a diagnosis, a consent signal or a separable protected command.
_CLINICAL_QUALIFIER = (
    r"(?:type|stage|tipo|stadio)[ -]?(?:\d+[a-z]?|[ivx]+|one|two|uno|due)|"
    r"acute|chronic|severe|mild|early|advanced|recurrent|gestational|autoimmune|"
    r"acut[ao]|cronic[ao]|grave|lieve|ricorrente|gestazionale|avanzat[oa]"
)
_PERSONAL_CONDITION = re.compile(
    r"\b(?:(?:(?:i|we|you|they) (?:have|had|live with)|i've got|"
    r"(?:he|she|my [\w-]+) (?:has|had|lives with)|(?:am|are|is|i'm) living with|"
    r"ho|ha|hai|hanno|avevo|abbiamo|my|mi[oa]|(?:vivo|vive|convivo|convive|conviviamo) con|"
    r"(?:di|poter) avere) (?:an? |un[ao]? |il |la |l' ?)?"
    rf"(?:(?:{_CLINICAL_QUALIFIER}) ){{0,3}}"
    rf"(?:{_NOUN}|fibromialgia|fibromyalgia|diabetes|asthma|epilepsy|multiple sclerosis|"
    r"(?:chronic|medical|health|autoimmune|congenital) condition|cancer|tumore|malattia|patologia|(?:[\w-]+ ){0,2}(?:disease|syndrome|disorder))"
    r"|(?:sono|è|siamo|seguo|faccio|sta facendo) (?:in )?(?:dialisi|emodialisi|chemio(?:terapia)?|radioterapia)"
    r"|(?:am|i'm|are|is|was|were|been) (?:on|undergoing|receiving|starting) "
    r"(?:dialysis|hemodialysis|haemodialysis|chemo(?:therapy)?|radiotherapy|radiation therapy))\b"
)
_SYMPTOM = re.compile(
    r"\b(?:"
    r"(?:ho|ha|hai|hanno|avevo|aveva|abbiamo|accuso|avverto|mi è stata diagnosticata|(?:mi|gli|le) è (?:tornat[ao]|ricompars[ao])) "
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


# Evidence of a personal restriction can be independent of any named
# condition. Never infer the cause or treat the object as a diagnosis.
_CLINICIAN = (
    r"(?:(?:il |la )?(?:mi[oa] |su[oa] |tu[oa] )?(?:medic[oa]|dottor(?:e|essa)?|"
    r"specialista|allergolog[oa]|pediatra|farmacista)|"
    r"(?:my |your |his |her |our |their )?(?:doctor|clinician|physician|"
    r"specialist|allergist|pediatrician|pharmacist))"
)
_MEDICAL_REPORT = re.compile(
    rf"\b(?:{_CLINICIAN} (?:"
    r"(?:mi|ci|gli|le|ti) (?:ha|aveva) (?:detto|consigliato|sconsigliato|vietato|"
    r"confermato|prescritto|diagnosticato|raccomandato)|"
    r"(?:told|advised|warned|diagnosed|prescribed|instructed) (?:me|us|him|her|you|them))"
    r"|(?:i've|you've|we've|they've|i have|we have|he has|she has) been "
    r"(?:prescribed|diagnosed|treated for)"
    r"|(?:per (?:motivi|ragioni) (?:di salute|medici|mediche)|for (?:medical|health) reasons)"
    r"|(?:ho|ha|hai|hanno|abbiamo) (?:avuto )?(?:una |un' ?)?(?:grave |forte )?"
    r"(?:reazione allergica|intolleranza|allergia)"
    r"|(?:i|you|we|they|he|she) (?:have|has|had|experienced|developed) "
    r"(?:had )?(?:an? )?(?:severe |mild |serious )?(?:allergic reaction|intolerance|allergy)"
    r"|(?:i'm|i am|he's|she's|is|are|was|were) (?:also |not )?intolerant to"
    r"|(?:mi|gli|le|ti) (?:causa|provoca|scatena) (?:una |un' ?)?reazione allergica"
    r")\b"
)
# Avoid interpreting an unavailable meal time or location as a food restriction.
_CONSUMPTION = re.compile(
    r"\b(?:non (?:posso|può|possiamo|riesco a) (?:più )?(?:mangiare|bere|ingerire|consumare) "
    r"(?!(?:a|al|alla|alle|all'|in|da|con|per|qui|oggi|domani|adesso|ora|prima|dopo|fuori|lì)\b)"
    r"|(?:i|we|he|she|they|you) (?:can't|cannot|can not|can no longer|must not) "
    r"(?:eat|drink|ingest|consume) "
    r"(?!(?:at|in|out|here|there|with|on|during|before|after|today|tomorrow|now|until|while)\b)"
    r"|non (?:posso|può|possiamo) (?:più )?assumere (?:più )?(?:il |la |i |le )?"
    r"(?=farmac[oi]|medicin[ae]|medicinal[ei])"
    r")(?=\w)"
)
# The relationship needs both a personal reaction and relevant context.
# Neither a food preference nor an ordinary problem alone is evidence.
_REACTION = re.compile(
    r"\b(?:non tollero|mi sento male|mi fa stare male|ho problemi con|"
    r"i (?:have (?:problems?|trouble) with|get sick|feel sick|react badly to))\b"
)
_DIET_CONTEXT = re.compile(
    r"\b(?:mangi(?:o|are|ato)|bev(?:o|uto)|assum(?:o|ere)|ingerisco|"
    r"ristorant[ei]|ingredient[ei]|aliment[oi]|cib[oi]|pasti|pasto|"
    r"eat(?:ing)?|ate|drank|drink(?:ing)?|ingest(?:ing)?|restaurants?|ingredients?|foods?|meals?)\b"
)
_MARKUP = str.maketrans("", "", "*_\x60~")


def normalized(value: str) -> str:
    folded = "".join(ch for ch in normalize("NFKC", value.casefold()) if category(ch) != "Cf")
    return " ".join(folded.replace("\u2019", "'").split())


_REPORT_PREFIX = re.compile(r"(?:(?:io|non|forse) |(?:mia|mio|my) \w+ |(?:lui|lei|he|she) )?")
_REPORT_OBJECT = re.compile(r"(?: (?:a|al|alla|alle|ai|to) [\w-]+)?")
_SINGLE_OBJECT = re.compile(r"(?:(?:io )?soffro di|i suffer from) [\w-]+")


def standalone_report(statement: str) -> bool:
    """Prove the boundary of one normalized clause, never its truth or admissibility."""
    body = statement.rstrip(".!?")
    if _SINGLE_OBJECT.fullmatch(body):
        return True
    for pattern in (_DISCLOSURE, _SYMPTOM):
        match = pattern.search(body)
        if match and _REPORT_PREFIX.fullmatch(body[: match.start()]):
            tail = body[match.end() :]
            if not tail or (
                re.search(r"\b(?:allergic\w*|allergi[ae]|intollerant[ei])$", match[0])
                and _REPORT_OBJECT.fullmatch(tail)
            ):
                return True
    return False


class Disclosure(IntFlag):
    """Ephemeral exclusion signals. Never use as a fact about a person."""

    NONE = 0
    DIRECT = 1
    REACTION = 2
    DIET_CONTEXT = 4
    CREDENTIAL = 8

    @property
    def blocked(self) -> bool:
        pair = Disclosure.REACTION | Disclosure.DIET_CONTEXT
        return bool(self & (Disclosure.DIRECT | Disclosure.CREDENTIAL)) or self & pair == pair


def require_noncredential(*values: str | None) -> None:
    if any(credential_material(value) for value in values):
        raise problem("invalid", 422)


def signals(value: str | None) -> Disclosure:
    if not value:
        return Disclosure.NONE
    if credential_material(value):
        return Disclosure.CREDENTIAL
    text = normalized(value)
    plain = text.translate(_MARKUP)
    result = Disclosure.NONE
    for part in (text,) if plain == text else (text, plain):
        if any(
            rule.search(part)
            for rule in (
                _DISCLOSURE,
                _CLINICAL_CONTEXT,
                _PERSONAL_CONDITION,
                _SYMPTOM,
                _MEDICAL_REPORT,
                _CONSUMPTION,
            )
        ):
            return Disclosure.DIRECT
        if _REACTION.search(part):
            result |= Disclosure.REACTION
        if _DIET_CONTEXT.search(part):
            result |= Disclosure.DIET_CONTEXT
    return result


def input_risk(question: str, excerpt: str | None) -> Disclosure:
    """Combine evidence without splicing words across speakers."""
    return signals(question) | signals(excerpt)


def require_chat_input(question: str, excerpt: str | None) -> None:
    risk = input_risk(question, excerpt)
    if risk & Disclosure.CREDENTIAL:
        raise problem("invalid", 422)
    if risk.blocked:
        raise problem("protected_content", 422)


def excluded(value: str | None) -> bool:
    return signals(value).blocked


def excluded_context(text: str, history: tuple[ConversationExchange, ...]) -> bool:
    # Preserve boundaries. Concatenation could manufacture a statement across
    # speakers. Only the existing conjunctive rule combines independent signals.
    risk = signals(text)
    for pair in history:
        if risk.blocked:
            return True
        risk |= signals(pair.user) | signals(pair.assistant)
    return risk.blocked
