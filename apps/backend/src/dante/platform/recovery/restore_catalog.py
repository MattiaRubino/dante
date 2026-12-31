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


# Evaluate the provisioned roles independently of object definitions. Keep unrelated
# roles and configuration values, especially credentials, out of recovery evidence.
ACCESS_QUERY = """
WITH target AS (
    SELECT oid, datdba, datacl FROM pg_catalog.pg_database WHERE datname=current_database()
), roles AS MATERIALIZED (
    SELECT r.oid, r.rolname, r.rolconnlimit, r.rolcanlogin, r.rolinherit,
           r.rolsuper, r.rolcreatedb, r.rolcreaterole, r.rolreplication, r.rolbypassrls,
           r.rolname='dante_owner' AS owns,
           r.rolname='dante_runtime' AS runtime,
           CASE WHEN r.rolname='dante_observer' THEN 'search_path=pg_catalog'
                ELSE 'search_path=pg_catalog, dante, pg_temp' END = ANY(s.setconfig) AS trusted_path,
           t.oid AS db
      FROM pg_catalog.pg_roles r CROSS JOIN target t
      LEFT JOIN pg_catalog.pg_db_role_setting s ON s.setrole=r.oid AND s.setdatabase=t.oid
     WHERE r.rolname IN ('dante_owner','dante_migrator','dante_runtime','dante_observer')
), edges AS (
    SELECT m.roleid, m.member, m.grantor, m.admin_option, m.inherit_option, m.set_option,
           parent.rolname AS parent_name, child.rolname AS child_name
      FROM pg_catalog.pg_auth_members m
      JOIN pg_catalog.pg_roles parent ON parent.oid=m.roleid
      JOIN pg_catalog.pg_roles child ON child.oid=m.member
     WHERE m.roleid IN (SELECT oid FROM roles) OR m.member IN (SELECT oid FROM roles)
), approved AS (
    SELECT count(*)=4 AND bool_and(
        rolcanlogin = (NOT owns) AND rolinherit = owns
        AND NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)
        AND (owns OR coalesce(trusted_path, false))
        AND has_database_privilege(oid, db, 'TEMP')=owns
        AND NOT has_database_privilege(oid, db, 'CREATE')
        AND (owns OR has_database_privilege(oid, db, 'CONNECT'))
        AND has_schema_privilege(oid, 'dante', 'USAGE')=(owns OR runtime)
        AND has_schema_privilege(oid, 'dante', 'CREATE')=owns
        AND has_schema_privilege(oid, 'public', 'USAGE')=owns
        AND NOT has_schema_privilege(oid, 'public', 'CREATE')
    ) AS ok FROM roles
), memberships AS (
    SELECT count(*)=2
       AND count(*) FILTER (WHERE parent_name='dante_owner' AND child_name='dante_migrator'
                            AND NOT admin_option AND NOT inherit_option AND set_option)=1
       AND count(*) FILTER (WHERE parent_name='pg_read_all_stats' AND child_name='dante_observer'
                            AND NOT admin_option AND inherit_option AND NOT set_option)=1 AS ok
      FROM edges
), defaults AS (
    SELECT defaclrole, defaclnamespace, defaclobjtype, defaclacl
      FROM pg_catalog.pg_default_acl
     WHERE defaclrole IN (SELECT oid FROM roles)
       AND defaclnamespace IN (0, 'dante'::regnamespace)
)
SELECT encode(sha256(convert_to(jsonb_build_array(
    'access-v1', t.oid, t.datdba, t.datacl,
    (SELECT jsonb_agg(jsonb_build_array(oid,rolname,rolconnlimit) ORDER BY oid) FROM roles),
    (SELECT jsonb_agg(to_jsonb(e) ORDER BY e.member,e.roleid) FROM edges e),
    (SELECT jsonb_agg(to_jsonb(d) ORDER BY defaclrole,defaclnamespace,defaclobjtype) FROM defaults d)
)::text, 'UTF8')), 'hex')
  FROM target t
 WHERE (SELECT ok FROM approved) AND (SELECT ok FROM memberships)
   AND NOT EXISTS (SELECT FROM aclexplode(t.datacl) WHERE grantee=0)
"""

# One statement, one snapshot, two separate comparisons. A failed check is NULL.
RECOVERY_EVIDENCE = f"SELECT ({CATALOG_QUERY}), ({ACCESS_QUERY})"
