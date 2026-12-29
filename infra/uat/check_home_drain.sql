-- Deployment owner only. Check both sides of provisioning with the API stopped.
-- Home did not have chat_turn before revision 203. Never read conversation text.
DO $guard$
BEGIN
    IF EXISTS (
        SELECT FROM pg_stat_activity
        WHERE datname = current_database() AND usename = 'dante_runtime'
    ) OR EXISTS (
        SELECT FROM pg_prepared_xacts
        WHERE database = current_database() AND owner = 'dante_runtime'
    ) THEN
        RAISE EXCEPTION 'Home runtime still connected or prepared' USING ERRCODE = '55006';
    END IF;
    IF to_regclass('dante.chat_turn') IS NOT NULL THEN
        IF EXISTS (SELECT FROM dante.chat_turn WHERE status = 'running') THEN
            RAISE EXCEPTION 'Home turns still running' USING ERRCODE = '55006';
        END IF;
    END IF;
END
$guard$;
