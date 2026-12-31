"""Read-only, owner-scoped withdrawal check on an isolated recovery candidate."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.sql.elements import TextClause

READER_VERSION = "private-move-reader-v1"


@dataclass(frozen=True, slots=True, repr=False)
class RetiredChat:
    """Confirmed by the withdrawal authority independently of the restored database."""

    account: UUID
    person: UUID
    chat: UUID
    client: UUID
    revision: int


def withdrawal_check(proof: RetiredChat) -> TextClause:
    """Inspect in a fresh transaction after owner replay, before enabling private reads.

    Search and summaries read the canonical conversation and turn rows. No projection
    of their content leaves this query. Independent personal facts and adopted
    schedule entries are outside the withdrawal. A missing row is not evidence.
    """
    return text("""
        SELECT EXISTS (
            SELECT FROM dante.chat_conversation c
            JOIN dante.account_application_context a USING (account_ref)
            WHERE c.chat_ref=:chat AND c.client_ref=:client
              AND c.account_ref=:account AND a.self_person_ref=:person
              AND c.revision=:revision AND c.deleted AND c.title=''
              AND c.head_ref IS NULL AND c.read_ref IS NULL
              AND NOT EXISTS (
                  SELECT FROM dante.chat_turn t
                  WHERE t.chat_ref=c.chat_ref AND (
                      t.status<>'deleted' OR t.question<>'' OR t.answer IS NOT NULL
                      OR t.quotation IS NOT NULL OR t.presentation_state IS NOT NULL
                      OR t.view_zone_id IS NOT NULL OR t.read_zone IS NOT NULL
                      OR t.timeline_day IS NOT NULL OR t.timeline_action IS NOT NULL
                      OR t.availability_receipt IS NOT NULL
                      OR t.proposal_activity_ref IS NOT NULL OR t.proposal_revision IS NOT NULL
                      OR EXISTS (
                          SELECT FROM dante.memory_support s
                          WHERE s.account_ref=c.account_ref AND s.self_person_ref=a.self_person_ref
                            AND (s.turn_ref=t.turn_ref OR s.root_ref=t.turn_ref)
                      )
                  )
              )
              AND NOT EXISTS (
                  SELECT FROM dante.memory_habit_origin h WHERE h.chat_ref=c.chat_ref
              )
              AND NOT EXISTS (
                  SELECT FROM dante.memory_period_work w WHERE w.chat_ref=c.chat_ref
              )
        )
    """).bindparams(
        account=proof.account,
        person=proof.person,
        chat=proof.chat,
        client=proof.client,
        revision=proof.revision,
    )
