"""Bounded read cursors and explicitly confirmed personal planning preferences."""

from alembic import op

revision = "20261221_205"
down_revision = "20261220_204"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""ALTER TABLE dante.chat_turn ADD COLUMN view_zone_id text""")
    op.execute("""ALTER TABLE dante.chat_turn ADD COLUMN timeline_day date""")
    op.execute("""ALTER TABLE dante.chat_turn ADD COLUMN read_zone text""")
    op.execute("""ALTER TABLE dante.chat_turn ADD COLUMN proposal_activity_ref uuid""")
    op.execute("""ALTER TABLE dante.chat_turn ADD COLUMN proposal_revision uuid""")
    op.execute(
        """GRANT UPDATE(view_zone_id,timeline_day,read_zone,proposal_activity_ref,proposal_revision) ON dante.chat_turn TO dante_runtime"""
    )
    op.execute(
        """ALTER TABLE dante.chat_turn ADD CONSTRAINT fk_chat_proposal_activity FOREIGN KEY(proposal_activity_ref) REFERENCES dante.activity_intention(activity_ref) ON DELETE SET NULL"""
    )
    op.execute(
        """ALTER TABLE dante.account_application_context ADD CONSTRAINT uq_context_owner_person UNIQUE (account_ref,self_person_ref)"""
    )
    op.execute(
        """ALTER TABLE dante.account_application_context ADD COLUMN memory_paused boolean, ADD COLUMN memory_revision uuid"""
    )
    op.execute(
        """GRANT UPDATE(memory_paused,memory_revision) ON dante.account_application_context TO dante_runtime"""
    )
    op.execute(
        """ALTER TABLE dante.activity_intention ADD CONSTRAINT uq_intention_owner_person UNIQUE (activity_ref,self_person_ref)"""
    )
    op.execute("""CREATE TABLE dante.activity_preference (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        activity_ref uuid NOT NULL,
        temporary boolean NOT NULL,
        minutes integer,
        period text,
        zone_id text NOT NULL,
        since_at timestamp with time zone NOT NULL,
        until_at timestamp with time zone,
        confirmed_at timestamp with time zone NOT NULL,
        revision uuid NOT NULL,
        CONSTRAINT pk_activity_preference PRIMARY KEY(account_ref,activity_ref,temporary),
        CONSTRAINT fk_preference_owner FOREIGN KEY(account_ref,self_person_ref) REFERENCES dante.account_application_context(account_ref,self_person_ref) ON DELETE CASCADE,
        CONSTRAINT fk_preference_activity FOREIGN KEY(activity_ref,self_person_ref) REFERENCES dante.activity_intention(activity_ref,self_person_ref) ON DELETE CASCADE,
        CONSTRAINT ck_activity_preference_value CHECK ((minutes IS NOT NULL OR period IS NOT NULL) AND minutes BETWEEN 1 AND 1440 AND period IN ('morning','afternoon','evening')),
        CONSTRAINT ck_activity_preference_window CHECK ((temporary = (until_at IS NOT NULL)) AND (until_at IS NULL OR until_at > since_at) AND char_length(zone_id) BETWEEN 1 AND 255)
    )""")
    op.execute("""GRANT SELECT, INSERT, DELETE ON dante.activity_preference TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Personal preferences require a forward migration")
