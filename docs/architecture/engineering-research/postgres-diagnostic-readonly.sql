-- DANTE research, Studio 04, v0.4. DRAFT: reviewed against PG18 docs, NOT run on a PG server.
-- Run ONLY against a disposable or explicitly authorized diagnostic instance.
-- psql -X -v ON_ERROR_STOP=1 -f postgres-diagnostic-readonly.sql
-- Connection is supplied by operator via existing safe connection configuration.
-- No credentials, actor IDs, query texts, bindings, data rows, settings changes, resets or EXPLAIN ANALYZE writes.
-- Statistics are cumulative and sampled, not an isolated benchmark. Capture separately before/after.
\set ON_ERROR_STOP on
BEGIN READ ONLY;
SET LOCAL statement_timeout = '10s';
SET LOCAL lock_timeout = '2s';
SELECT version(), current_setting('server_version_num') AS version_num;
SELECT name, setting, unit, source
FROM pg_settings
WHERE name IN ('shared_buffers','effective_cache_size','work_mem','hash_mem_multiplier',
 'maintenance_work_mem','autovacuum_work_mem','max_connections','max_worker_processes',
 'max_parallel_workers','max_parallel_workers_per_gather','io_method','io_workers',
 'io_max_concurrency','effective_io_concurrency','maintenance_io_concurrency',
 'track_io_timing','track_wal_io_timing','track_functions','jit','jit_above_cost',
 'random_page_cost','seq_page_cost','plan_cache_mode','autovacuum',
 'autovacuum_vacuum_scale_factor','autovacuum_analyze_scale_factor',
 'checkpoint_timeout','max_wal_size','min_wal_size','fsync','full_page_writes','synchronous_commit')
ORDER BY name;
SELECT extname, extversion FROM pg_extension ORDER BY extname;

-- Index and table health (not exact counts/bloat estimates). Table sizes include indexes/TOAST separately.
SELECT schemaname,relname, n_live_tup,n_dead_tup,n_tup_ins,n_tup_upd,n_tup_hot_upd,n_tup_del,
       CASE WHEN n_tup_upd>0 THEN round(100.0*n_tup_hot_upd/n_tup_upd,2) END AS hot_pct,
       seq_scan,seq_tup_read,idx_scan,idx_tup_fetch, last_autovacuum,last_autoanalyze,
       pg_table_size(relid) AS table_bytes,pg_indexes_size(relid) AS index_bytes,
       pg_total_relation_size(relid) AS total_bytes
FROM pg_stat_user_tables WHERE schemaname='dante'
ORDER BY total_bytes DESC,relname;
SELECT s.relname,s.indexrelname,s.idx_scan,s.idx_tup_read,s.idx_tup_fetch,
       pg_relation_size(s.indexrelid) AS bytes,
       i.indisunique,i.indisprimary,i.indisvalid,i.indisready
FROM pg_stat_user_indexes s JOIN pg_index i ON i.indexrelid=s.indexrelid
WHERE s.schemaname='dante' ORDER BY bytes DESC,s.indexrelname;

-- Verify role/function planner metadata, not function source or contents.
SELECT p.proname, pg_get_function_identity_arguments(p.oid) AS arguments,
       p.proretset,p.procost,p.prorows,p.provolatile,p.proparallel,p.prosecdef,
       p.proconfig IS NOT NULL AS has_function_settings
FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
WHERE n.nspname='dante' AND p.proname IN (
 'get_self_occurrence','is_self_recurring_occurrence_superseded',
 'get_self_activity_schedule_roles','list_self_expected_occurrences_in_window',
 'list_self_temporal_objectives','list_self_life_area_assignments',
 'begin_self_event_occurrence_checkpoint','materialize_self_event_occurrence_candidate',
 'begin_self_routine_occurrence_checkpoint','materialize_self_routine_occurrence_candidate')
ORDER BY p.proname,arguments;
SELECT funcname,calls,total_time,self_time FROM pg_stat_user_functions
WHERE schemaname='dante' ORDER BY total_time DESC,funcname;

-- Aggregate wait states without query text or individual sessions. Instantaneous sample only.
SELECT backend_type,state,wait_event_type,wait_event,count(*) AS connections
FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid()
GROUP BY backend_type,state,wait_event_type,wait_event ORDER BY connections DESC;
SELECT backend_type,object,context,reads,read_bytes,read_time,writes,write_bytes,write_time,fsyncs,fsync_time,stats_reset
FROM pg_stat_io ORDER BY backend_type,object,context;
SELECT num_timed,num_requested,num_done,write_time,sync_time,buffers_written,stats_reset FROM pg_stat_checkpointer;
SELECT wal_records,wal_fpi,wal_bytes,wal_buffers_full,stats_reset FROM pg_stat_wal;
SELECT datname,xact_commit,xact_rollback,blks_read,blks_hit,temp_files,temp_bytes,deadlocks,stats_reset
FROM pg_stat_database WHERE datname=current_database();

-- pg_stat_statements if installed. Qualified extension schema, no query text or parameters.
-- A dedicated monitoring role may be required; missing privileges must not be bypassed.
SELECT format($q$SELECT queryid,toplevel,calls,total_plan_time,total_exec_time,mean_exec_time,
 rows,shared_blks_hit,shared_blks_read,temp_blks_read,temp_blks_written,wal_records,wal_bytes
 FROM %I.pg_stat_statements WHERE dbid=(SELECT oid FROM pg_database WHERE datname=current_database())
 ORDER BY total_exec_time DESC LIMIT 50$q$,n.nspname)
FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace
WHERE e.extname='pg_stat_statements'
\gexec
ROLLBACK;
