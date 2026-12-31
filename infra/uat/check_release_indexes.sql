-- Catalog only. A matching schema dump cannot certify concurrent index builds.
SELECT NOT EXISTS (
    SELECT FROM pg_catalog.pg_index i
    JOIN pg_catalog.pg_class t ON t.oid = i.indrelid
    WHERE t.relnamespace = pg_catalog.to_regnamespace('dante')
      AND NOT (i.indisvalid AND i.indisready AND i.indislive)
) AND NOT EXISTS (
    SELECT FROM pg_catalog.pg_stat_progress_create_index p
    JOIN pg_catalog.pg_class t ON t.oid = p.relid
    WHERE p.datname = current_database()
      AND t.relnamespace = pg_catalog.to_regnamespace('dante')
);
