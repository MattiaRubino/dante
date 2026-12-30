"""MIG-B. Keep confirmed multi-sitting conditions separate from interval watches."""

from alembic import op

revision = "20270102_242"
down_revision = "20270101_241"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.plan_watch (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        watch_ref uuid NOT NULL,
        epoch bigint NOT NULL,
        generation bigint NOT NULL,
        history_ref uuid NOT NULL,
        terms_ref uuid NOT NULL,
        admitted_at timestamp with time zone NOT NULL,
        deadline timestamp with time zone NOT NULL,
        cadence bigint NOT NULL,
        state text NOT NULL,
        changed_at timestamp with time zone NOT NULL,
        position bigint NOT NULL,
        card_ref uuid,
        basis_ref uuid,
        slots integer[],
        starts timestamp with time zone[],
        ends timestamp with time zone[],
        CONSTRAINT pk_plan_watch PRIMARY KEY (account_ref, self_person_ref, watch_ref),
        CONSTRAINT fk_plan_watch_epoch FOREIGN KEY (account_ref, self_person_ref, epoch) REFERENCES dante.watch_epoch(account_ref, self_person_ref, epoch),
        CONSTRAINT ck_plan_watch_state CHECK (state IN ('ACTIVE','STOPPED','EXPIRED','PUBLISHED')),
        CONSTRAINT ck_plan_watch_limits CHECK (epoch > 0 AND generation > 0 AND cadence BETWEEN 1 AND 86400 AND position >= 0),
        CONSTRAINT ck_plan_watch_time CHECK (admitted_at < deadline AND admitted_at <= changed_at AND (state NOT IN ('ACTIVE','PUBLISHED') OR changed_at < deadline)),
        CONSTRAINT ck_plan_watch_receipt CHECK ((state = 'PUBLISHED' AND position > 0 AND card_ref IS NOT NULL AND basis_ref IS NOT NULL AND slots IS NOT NULL AND starts IS NOT NULL AND ends IS NOT NULL) OR (state <> 'PUBLISHED' AND card_ref IS NULL AND basis_ref IS NULL AND slots IS NULL AND starts IS NULL AND ends IS NULL)),
        CONSTRAINT ck_plan_watch_card CHECK (slots IS NULL OR (cardinality(slots) BETWEEN 1 AND 100 AND cardinality(starts) = cardinality(slots) AND cardinality(ends) = cardinality(slots) AND array_ndims(slots) = 1 AND array_ndims(starts) = 1 AND array_ndims(ends) = 1 AND array_position(slots,NULL) IS NULL AND array_position(starts,NULL) IS NULL AND array_position(ends,NULL) IS NULL AND 0 <= ALL(slots) AND 100 > ALL(slots) AND deadline <= ALL(starts)))
    )""")
    op.execute("""GRANT SELECT, INSERT, UPDATE(state, changed_at, position, card_ref, basis_ref, slots, starts, ends)
        ON dante.plan_watch TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Preserve plan watch receipts through forward revisions")
