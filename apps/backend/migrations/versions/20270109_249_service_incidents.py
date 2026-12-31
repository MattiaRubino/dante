"""MIG-B. Durable operator decisions and ordered delivery, separate from personal notices."""

from alembic import op

revision = "20270109_249"
down_revision = "20270108_248"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.service_incident (
        environment text NOT NULL,
        service_ref uuid NOT NULL,
        owner_ref uuid NOT NULL,
        fault text NOT NULL,
        observed_at timestamp with time zone NOT NULL,
        condition text NOT NULL,
        severity bigint NOT NULL,
        impact uuid[] NOT NULL,
        reconciled boolean NOT NULL,
        inhibited boolean NOT NULL,
        announced_at timestamp with time zone,
        announced_severity bigint,
        announced_impact uuid[],
        stable_since timestamp with time zone,
        CONSTRAINT pk_service_incident PRIMARY KEY (environment, service_ref, owner_ref, fault),
        CONSTRAINT ck_service_incident_state CHECK (environment = 'prod' AND fault IN ('service','source','notification','access','duplicate','stale_worker') AND isfinite(observed_at) AND condition IN ('breach','clear','uncertain') AND severity >= 0 AND coalesce(array_ndims(impact),1) = 1 AND array_position(impact,NULL) IS NULL AND (stable_since IS NULL OR (isfinite(stable_since) AND stable_since <= observed_at AND condition = 'clear' AND reconciled AND announced_at IS NOT NULL)) AND ((announced_at IS NULL AND announced_severity IS NULL AND announced_impact IS NULL) OR (announced_at IS NOT NULL AND isfinite(announced_at) AND announced_at <= observed_at AND announced_severity IS NOT NULL AND announced_severity >= 0 AND announced_impact IS NOT NULL AND coalesce(array_ndims(announced_impact),1) = 1 AND array_position(announced_impact,NULL) IS NULL)))
    )""")
    op.execute("""GRANT SELECT, INSERT, UPDATE (observed_at, condition, severity, impact, reconciled, inhibited, announced_at, announced_severity, announced_impact, stable_since)
        ON dante.service_incident TO dante_runtime""")
    op.execute("""CREATE TABLE dante.service_alert (
        environment text NOT NULL,
        service_ref uuid NOT NULL,
        owner_ref uuid NOT NULL,
        fault text NOT NULL,
        observed_at timestamp with time zone NOT NULL,
        delivery_ref uuid NOT NULL,
        action text NOT NULL,
        severity bigint NOT NULL,
        lease_ref uuid,
        lease_until timestamp with time zone,
        CONSTRAINT pk_service_alert PRIMARY KEY (environment, service_ref, owner_ref, fault, observed_at),
        CONSTRAINT ck_service_alert_state CHECK (uuid_extract_version(delivery_ref) IS NOT DISTINCT FROM 7 AND isfinite(observed_at) AND action IN ('open','update','resolved') AND severity >= 0 AND ((lease_ref IS NULL AND lease_until IS NULL) OR (lease_ref IS NOT NULL AND uuid_extract_version(lease_ref) IS NOT DISTINCT FROM 7 AND lease_until IS NOT NULL AND isfinite(lease_until) AND lease_until > observed_at))),
        CONSTRAINT fk_service_alert_group FOREIGN KEY (environment, service_ref, owner_ref, fault) REFERENCES dante.service_incident (environment, service_ref, owner_ref, fault),
        CONSTRAINT uq_service_alert_delivery UNIQUE (delivery_ref)
    )""")
    op.execute("""GRANT SELECT, INSERT, DELETE, UPDATE (lease_ref, lease_until)
        ON dante.service_alert TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Preserve operational incident state and pending delivery")
