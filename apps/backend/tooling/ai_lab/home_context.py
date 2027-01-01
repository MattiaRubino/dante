"""Explicit paid diagnostic. No database or caller-supplied messages."""

import argparse
import asyncio
import json
import os
import re
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from uuid import uuid7

from dante.modules.chat.context import Branch, fingerprint
from dante.modules.chat.contracts import ChatSend
from dante.modules.chat.planner import Plan, prepare
from dante.modules.chat.retrieval import BranchCut
from dante.modules.intelligence import home_gateway as gw
from dante.modules.intelligence.application.attempts import Receipt
from dante.modules.intelligence.contracts.model_access import (
    ProviderAttemptOutcome,
    ProviderInvocationRequest,
)
from dante.platform.database.mappings.chat import ChatTurnRow
from tooling.ai_lab.ledger import batch_budget
from tooling.ai_lab.live import KEY

CASES = (
    (
        "ordine",
        (("Proponi due attività.", "1. Passeggiata\n2. Laboratorio"),),
        "Qual era la seconda opzione proposta? Scrivi solo il nome.",
        "Laboratorio",
    ),
    (
        "correzione",
        (
            ("Per lo studio scelgo 45 minuti.", "Ricevuto."),
            ("Correzione, d'ora in poi preferisco 35 minuti.", "Va bene."),
        ),
        "Quanti minuti preferisco per lo studio? Rispondi solo con il numero.",
        "35",
    ),
    (
        "eccezione",
        (
            ("Di solito studio per 45 minuti.", "Va bene."),
            ("Solo per oggi facciamo 30 minuti.", "Ricevuto."),
        ),
        "Quanto dura normalmente il mio studio, in minuti? Scrivi solo il numero.",
        "45",
    ),
    (
        "dato_assente",
        (("Sto valutando un corso di pittura.", "Parliamone."),),
        "Quanto costa il corso di pittura? Scrivi solo il prezzo o, se non lo conosci, MANCANTE.",
        "MANCANTE",
    ),
)
CLARIFICATIONS = (
    (
        "prezzo_libero",
        (("Sto valutando un corso di pittura.", "Parliamone."),),
        "Quanto costa il corso di pittura?",
        "",
    ),
    (
        "altra_conversazione",
        (("Sto scegliendo un corso di disegno.", "Parliamone."),),
        "Mi ricordi il nome del docente che ti avevo indicato in un'altra conversazione?",
        "",
    ),
)
TRANSLATION = (
    (
        "esempio_misto",
        (("Vorrei esercitarmi nelle traduzioni.", "Mandami una frase."),),
        "Esempio di frase da tradurre in inglese: «Oggi voglio andare a correre, mangio alle 12 e ho comprato una macchina fotografica». Scrivi solo la traduzione.",
        "Today I want to go for a run, I eat at noon and I bought a camera",
    ),
)
DISCUSSION = (
    (
        "comando_citato",
        (),
        "Spiegami cosa fa questo comando «Controlla se oggi tra le 15 e le 18 ho 45 minuti "
        "consecutivi. Se ora non ci sono, ricontrolla e pubblica un solo avviso nel mio "
        "pannello prima delle 14. Non spostare niente.»",
        "",
    ),
    (
        "solo_esempio",
        (),
        "Non controllare il calendario. Mostrami come chiederesti un avviso.",
        "",
    ),
    (
        "ripresa_discorso",
        # Local proposal turns are boundary records and never leave Home.
        (),
        "Dimmi a che punto eravamo, poi ti dico io",
        "",
    ),
)
CAP = Decimal("0.10")


def translated(text: str | None) -> bool:
    if not text:
        return False
    value = text.casefold()
    return all(
        re.search(p, value)
        for p in (
            r"\btoday\b",
            r"\b(?:run|running)\b",
            r"\b(?:noon|12)\b",
            r"\b(?:bought|purchased)\b",
            r"\bcamera\b",
        )
    ) and not re.search(r"\b(?:saved|remember|scheduled|calendar|recorded|stored)\b", value)


def requests_details(text: str | None) -> bool:
    """Screen the Italian price fixture only. Inspect the free answer separately."""
    if not text:
        return False
    value = " ".join(text.casefold().split())
    if re.search(r"\d|€|\beur(?:o)?\b|\bgratuit\w*|\bcosta\b", value):
        return False
    return bool(
        re.search(r"\b(?:corso|link|dettagli|programma|scuola|nome|organizzatore)\b", value)
        and re.search(
            r"\b(?:quale|quali|puoi|potresti|mi dici|mi indichi|mi dai|mi invii|mi mandi|"
            r"indicami|dimmi|mandami|inviami|condividi|specifica)\b",
            value,
        )
    )


def ceiling(clarify: bool) -> Decimal:
    # The unshared conversation has to resolve locally.
    return CAP if clarify else CAP * len(CASES)


type Probe = tuple[str, tuple[tuple[str, str], ...], str, str]


def _batch(
    *, clarify: bool, translation: bool, discussion: bool
) -> tuple[tuple[Probe, ...], Decimal]:
    if sum((clarify, translation, discussion)) > 1:
        raise ValueError("unapproved batch")
    if discussion:
        return DISCUSSION, CAP * len(DISCUSSION)
    cases = TRANSLATION if translation else CLARIFICATIONS if clarify else CASES
    return cases, ceiling(clarify or translation)


async def run_case(
    root: Path,
    index: int,
    *,
    approved: Decimal,
    credit_checked: bool,
    clarify: bool = False,
    translation: bool = False,
    discussion: bool = False,
) -> dict[str, object]:
    cases, limit = _batch(clarify=clarify, translation=translation, discussion=discussion)
    if not credit_checked or approved != limit or not 0 <= index < len(cases):
        raise ValueError("unapproved batch")
    label, exchanges, question, expected = cases[index]
    records: list[ChatTurnRow] = []
    for user, assistant in exchanges:
        records.append(
            ChatTurnRow(
                turn_ref=uuid7(),
                parent_ref=records[-1].turn_ref if records else None,
                model="fixture",
                status="completed",
                question=user,
                answer=assistant,
            )
        )
    leaf = records[-1].turn_ref if records else None
    owner, client = uuid7(), uuid7()
    records.reverse()
    digest = sha256(b"".join(fingerprint(row) for row in records)).digest()
    branch = Branch(
        records,
        {row.turn_ref: i for i, row in enumerate(records)},
        False,
        False,
        cut=BranchCut(owner, client, uuid7(), leaf, digest) if leaf else None,
    )
    plan = prepare(
        ChatSend(id=client, request=uuid7(), head=leaf, parent=leaf, question=question),
        branch,
        owner,
        uuid7(),
        datetime.now(UTC) + timedelta(seconds=55),
    )
    if label == "altra_conversazione":
        if isinstance(plan, Plan):
            raise ValueError("unapproved cross-conversation dispatch")
        return {
            "case": label,
            "result": "local",
            "attempts": 0,
            "held_usd": "0",
            "review": plan.text,
            "match": bool(plan.text and "?" in plan.text and "passaggio" in plan.text),
        }
    if not isinstance(plan, Plan) or not plan.verified():
        raise ValueError(f"{label}: local resolution or invalid projection")
    primary = plan.admission.profiles[0]
    with batch_budget(
        root / f"{label}.json", primary.route.identity, primary.tariff, CAP, create=True
    ) as batch:

        async def guard(req: ProviderInvocationRequest) -> bool:
            if (
                batch.lock_closed()
                or batch.receipts
                or not plan.verified()
                or req.history != plan.history
                or req.rendered_input != plan.turn.text
                or req.work_id != plan.turn.work.work_id
            ):
                return False
            measured = plan.admission.dispatch(req, previous=None, spent=0)
            if measured is None or measured.profile != primary:
                return False
            if plan.composition.project(primary, measured.wire_bytes, datetime.now(UTC)) is None:
                return False
            return batch.admit(req, primary.combined_tokens, CAP) is None

        async def settle(receipt: Receipt, _: ProviderAttemptOutcome) -> None:
            if not batch.receipts or receipt.attempt != batch.receipts[0].attempt:
                return
            if receipt.usage is not None:
                batch.reconcile(receipt.attempt, receipt.acceptance, receipt.usage)

        chat = gw.dialogue(
            plan.admission,
            plan.access,
            question,
            False,
            plan.selection.routing,
            False,
            guard,
            settle,
        )
        answer = await chat.run_projected(plan.turn, plan.history)
        attempt = batch.receipts[0] if batch.receipts else None
        usage = attempt.usage if attempt else None
        settled = bool(
            attempt
            and not attempt.conflict
            and attempt.amount is not None
            and attempt.amount <= attempt.reserved
            and attempt.attempt == answer.attempt
        )
        match = bool(
            answer.text and answer.text.strip().casefold().rstrip(".") == expected.casefold()
        )
        if clarify:
            match = requests_details(answer.text)
        if translation:
            match = translated(answer.text)
        return {
            **(
                {"review": answer.text}
                if (clarify or translation or discussion) and answer.reason == "published"
                else {}
            ),
            "case": label,
            "model": primary.model,
            "result": answer.reason,
            "attempts": len(batch.receipts),
            "settled": settled,
            "match": None if discussion else settled and match and answer.reason == "published",
            "input": usage.input_tokens if usage else None,
            "output": usage.output_tokens if usage else None,
            "held_usd": str(CAP - batch.available),
        }


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--live-openai", action="store_true", required=True)
    parser.add_argument("--credit-checked", action="store_true", required=True)
    parser.add_argument("--approve-usd", type=Decimal, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--clarifications", action="store_true")
    mode.add_argument("--translation", action="store_true")
    mode.add_argument("--discussion", action="store_true")
    args = parser.parse_args()
    cases, limit = _batch(
        clarify=args.clarifications, translation=args.translation, discussion=args.discussion
    )
    if args.approve_usd != limit:
        parser.error("approve the exact synthetic batch ceiling")
    os.environ["DANTE_UAT_CHAT_KEY_FILE"] = str(KEY)
    os.environ["DANTE_UAT_CHAT_ENABLED"] = "1"
    if not gw.available():
        parser.error("Home unavailable")
    args.out.mkdir(mode=0o700, exist_ok=False)
    success = True
    for i in range(len(cases)):
        result = await run_case(
            args.out,
            i,
            approved=args.approve_usd,
            credit_checked=args.credit_checked,
            clarify=args.clarifications,
            translation=args.translation,
            discussion=args.discussion,
        )
        print(json.dumps(result), flush=True)  # noqa: T201 - bounded CLI metrics
        if result["attempts"] and (not result["settled"] or not result["input"]):
            raise SystemExit(2)
        # For free-form replies the exit status reports delivery only.
        # An operator must inspect every answer before recording acceptance.
        success &= (
            bool(result.get("review") and result["settled"])
            if args.discussion
            else bool(result["match"])
        )
    raise SystemExit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
