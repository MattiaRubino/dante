"""Structural evidence for a physical recovery on the same PostgreSQL cluster.

Run as the isolated recovery operator on both sides, using the same trusted
search path and server version. Object IDs are meaningful within this single
physical lineage. Exclude row counts, statistics and storage locations. Only
the digest leaves the catalog query. Never evaluate application functions.
"""

CATALOG_QUERY = """
WITH namespace AS (
    SELECT oid, nspowner, nspacl FROM pg_catalog.pg_namespace WHERE nspname = 'dante'
), relations AS MATERIALIZED (
    SELECT c.* FROM pg_catalog.pg_class c JOIN namespace n ON n.oid=c.relnamespace
), indexes AS MATERIALIZED (
    SELECT i.* FROM pg_catalog.pg_index i JOIN relations c ON c.oid=i.indrelid
), objects(kind, definition) AS (
    SELECT 'schema', jsonb_build_array(oid, nspowner, nspacl) FROM namespace
    UNION ALL
    SELECT 'relation', jsonb_build_array(
        oid, relname, relkind, relowner, relacl, relpersistence, relam,
        relrowsecurity, relforcerowsecurity, reloptions, relreplident
    ) FROM relations
    UNION ALL
    SELECT 'column', jsonb_build_array(
        a.attrelid, a.attnum, a.attname, a.atttypid, a.atttypmod, a.attcollation,
        a.attnotnull, a.attidentity, a.attgenerated, a.attacl, d.adbin::text
    ) FROM pg_catalog.pg_attribute a JOIN relations c ON c.oid=a.attrelid
      LEFT JOIN pg_catalog.pg_attrdef d ON d.adrelid=a.attrelid AND d.adnum=a.attnum
      WHERE a.attnum>0 AND NOT a.attisdropped
    UNION ALL
    SELECT 'constraint', jsonb_build_array(
        k.conrelid, k.conname, k.convalidated, k.conenforced, pg_catalog.pg_get_constraintdef(k.oid)
    ) FROM pg_catalog.pg_constraint k JOIN namespace n ON n.oid=k.connamespace
    UNION ALL
    SELECT 'index', jsonb_build_array(
        i.indexrelid, i.indrelid, pg_catalog.pg_get_indexdef(i.indexrelid)
    ) FROM indexes i
    UNION ALL
    SELECT 'trigger', jsonb_build_array(
        t.tgrelid, t.tgname, t.tgenabled, t.tgfoid, pg_catalog.pg_get_triggerdef(t.oid)
    ) FROM pg_catalog.pg_trigger t JOIN relations c ON c.oid=t.tgrelid
    UNION ALL
    SELECT 'routine', jsonb_build_array(
        p.oid, p.proowner, p.proacl, pg_catalog.pg_get_functiondef(p.oid)
    ) FROM pg_catalog.pg_proc p JOIN namespace n ON n.oid=p.pronamespace
      WHERE p.prokind IN ('f','p','w')
    UNION ALL
    SELECT 'policy', to_jsonb(p)
      FROM pg_catalog.pg_policy p JOIN relations c ON c.oid=p.polrelid
    UNION ALL
    SELECT 'rule', jsonb_build_array(
        r.ev_class, r.rulename, r.ev_enabled, pg_catalog.pg_get_ruledef(r.oid)
    ) FROM pg_catalog.pg_rewrite r JOIN relations c ON c.oid=r.ev_class
), fingerprints AS (
    SELECT sha256(convert_to(jsonb_build_array(kind, definition)::text, 'UTF8')) AS digest
    FROM objects
)
SELECT encode(sha256(string_agg(digest, ''::bytea ORDER BY digest)), 'hex')
  FROM fingerprints
 WHERE EXISTS (SELECT FROM relations WHERE relname='alembic_version')
   AND NOT EXISTS (
       SELECT FROM indexes WHERE NOT (indisvalid AND indisready AND indislive)
   )
"""
