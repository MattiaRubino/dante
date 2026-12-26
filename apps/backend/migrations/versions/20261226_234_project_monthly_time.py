"""Keep the civil query, never reuse a stale personalized monthly total."""

from alembic import op

revision = "20261226_234"
down_revision = "20261226_233"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql("""
        UPDATE dante.chat_turn
        SET answer=CASE WHEN request_language='it'
            THEN 'Non posso verificare il tempo registrato per questa attività.'
            ELSE 'I can''t verify the recorded time for this activity.' END
        WHERE status='completed' AND model='boundary'
          AND read_zone IS NOT NULL AND timeline_action IS NULL
          AND presentation_state IS NOT NULL
          AND CASE WHEN pg_input_is_valid(presentation_state,'jsonb') THEN
             jsonb_typeof(presentation_state::jsonb->'recorded_month')='string'
             AND presentation_state::jsonb->>'recorded_month' ~ '^[0-9]{4}-(0[1-9]|1[0-2])-01$'
             AND presentation_state::jsonb->>'activity_time' IS NULL
          ELSE FALSE END
        """)


def downgrade() -> None:
    raise RuntimeError("Preserve private monthly projections")
