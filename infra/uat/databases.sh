# Sourced by tooling/uat.sh, under its exclusive lock. Local machine only.
prod_state="$HOME/.local/share/dante/prod-local"
prod_keys="$HOME/.config/dante/secrets/prod-local"
prod_volume=dante-prod-local_prod-pg
prod() {
    docker compose --env-file /dev/null -p dante-prod-local -f infra/compose/prod-local.yaml "$@"
}
db_sql() {
    local target=$1
    shift
    if [[ $target == uat ]]; then
        compose exec -T uat-db psql -XAt -v ON_ERROR_STOP=1 -U postgres -d dante_uat "$@" </dev/null
    elif [[ $target == prod ]]; then
        prod exec -T prod-db psql -XAt -v ON_ERROR_STOP=1 -U postgres -d dante_prod "$@" </dev/null
    else
        fail "Unknown database target."
    fi
}
prod_identity() {
    local id mounted
    mounted=$(docker inspect --format '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql"}}{{.Name}}{{end}}{{end}}' "$(prod ps -q prod-db)")
    [[ $mounted == "$prod_volume" ]] || fail "Unexpected PROD local mount."
    id=$(db_sql prod -c 'SELECT system_identifier FROM pg_control_system()')
    [[ $id =~ ^[0-9]+$ && $id != "$(<"$state/cluster-id")" ]] || fail "Invalid or shared cluster."
    if [[ $1 == init ]]; then
        (set -C; printf '%s\n' "$id" > "$prod_state/cluster-id")
    fi
    [[ -f $prod_state/cluster-id && $id == "$(<"$prod_state/cluster-id")" ]] ||
        fail "PROD local cluster changed. Restore the original volume and keys."
}
init_reference() {
    verify_database
    require_compatible_home
    [[ ! -e $prod_state && ! -L $prod_state && ! -e $prod_keys && ! -L $prod_keys ]] ||
        fail "Existing local reference state. Use db-update."
    local volumes key
    volumes=$(docker volume ls -q)
    if grep -Fxq "$prod_volume" <<< "$volumes"; then
        fail "Existing PROD local volume. Restore its keys."
    fi
    mkdir -m 700 "$prod_state" "$prod_keys"
    for key in admin migrator observer runtime; do
        python3 -c 'import secrets; print(secrets.token_urlsafe(32))' > "$prod_keys/$key"
    done
    docker volume create "$prod_volume" >/dev/null
    prod up -d --wait --wait-timeout 120 prod-db
    prod_identity init
}
require_reference() {
    local key
    [[ -f $prod_state/cluster-id && ! -L $prod_state/cluster-id ]] ||
        fail "Missing PROD local identity. Use db-init only for first setup."
    docker volume inspect "$prod_volume" >/dev/null || fail "Missing PROD local volume."
    [[ -d $prod_keys && ! -L $prod_keys && $(stat -c %u:%a "$prod_keys") == "$DANTE_UAT_UID:700" ]] ||
        fail "Restore the local reference keys."
    for key in admin migrator observer runtime; do
        [[ -s $prod_keys/$key && ! -L $prod_keys/$key && $(stat -c %u:%a "$prod_keys/$key") == "$DANTE_UAT_UID:600" ]] ||
            fail "Unsafe or missing PROD local key."
    done
}
schema_digest() {
    # PG18 adds random psql restriction markers. Preserve DDL, ownership and grants.
    "$1" exec -T "$2" pg_dump -U postgres -d "$3" --schema-only </dev/null |
        sed -E '/^\\(un)?restrict /d' | sha256sum | cut -d' ' -f1
}
require_compatible_home() {
    # Never run the database-only path across the Home memory transition.
    # Inspect the actual graph rather than comparing revision names as dates.
    local deployed
    deployed=$(db_sql uat -c 'SELECT version_num FROM dante.alembic_version')
    (cd apps/backend && .venv/bin/python - "$deployed" <<'PY'
import sys
from alembic.config import Config
from alembic.script import ScriptDirectory

scripts = ScriptDirectory.from_config(Config(toml_file="pyproject.toml"))
deployed = scripts.get_revision(sys.argv[1])
if deployed is None or deployed.revision != sys.argv[1]:
    raise SystemExit("Unknown database revision.")
pending = scripts.iterate_revisions("head", deployed.revision)
if any(step.revision == "20261229_238" for step in pending):
    raise SystemExit("Home requires a coordinated application update. Use tooling/uat.sh update.")
PY
    )
}
# Probe code comes from the checkout, the consumer from the selected image.
# No Compose stack, application credentials, network or database access.
require_home_reader() {
    local result
    result=$(docker run --rm -i --pull=never --network=none --read-only --cap-drop ALL \
        --security-opt no-new-privileges --entrypoint python "dante-uat-api:$1" - \
        < infra/uat/check_home_reader.py) || fail "Could not verify the Home reader. Use a coordinated update."
    [[ $result == HOME_READER_OK ]] || fail "Unexpected Home reader result. Keep the release inactive."
}
require_home_drain() {
    local service drained
    service=$(compose ps --status running -q api) || fail "Could not verify API status."
    [[ -z $service ]] || fail "Home API is still running."
    drained=$(db_sql uat -c "$(<infra/uat/check_home_drain.sql)") || fail "Could not verify the Home drain."
    [[ $drained == DO ]] || fail "Home runtime connections, turns or executions remain. Keep the release inactive."
}
repository_head() {
    (cd apps/backend && .venv/bin/python -c 'from alembic.script import ScriptDirectory; from alembic.config import Config; print(ScriptDirectory.from_config(Config(toml_file="pyproject.toml")).get_current_head())')
}
require_ready_indexes() {
    local ready
    ready=$(db_sql "$1" -c "$(<infra/uat/check_release_indexes.sql)") ||
        fail "Could not verify indexes on $1."
    [[ $ready == t ]] ||
        fail "Unusable indexes on $1 or build in progress. Resolve before activation."
}
require_pair_indexes() {
    require_ready_indexes uat
    require_ready_indexes prod
}
check_pair() {
    local head uat_revision prod_revision uat_schema prod_schema extensions
    verify_database
    require_reference
    prod_identity check
    head=$(repository_head)
    uat_revision=$(db_sql uat -c 'SELECT version_num FROM dante.alembic_version')
    prod_revision=$(db_sql prod -c 'SELECT version_num FROM dante.alembic_version')
    [[ -n $head && $head == "$uat_revision" && $head == "$prod_revision" ]] ||
        fail "Revision mismatch. Repository=$head DEV/UAT=$uat_revision PROD-local=$prod_revision"
    uat_schema=$(schema_digest compose uat-db dante_uat)
    prod_schema=$(schema_digest prod prod-db dante_prod)
    [[ $uat_schema =~ ^[0-9a-f]{64}$ && $uat_schema == "$prod_schema" ]] ||
        fail "Schema drift. Inspect both schema-only dumps before proceeding."
    extensions='SELECT extname, extversion FROM pg_extension ORDER BY extname'
    local left right
    left=$(db_sql uat -c "$extensions")
    right=$(db_sql prod -c "$extensions")
    [[ -n $left && $left == "$right" ]] || fail "Extension versions differ."
    [[ $(db_sql prod -c 'SELECT NOT EXISTS (SELECT FROM dante.account)') == t ]] ||
        fail "Unexpected account in clean local reference."
    require_pair_indexes
    printf 'DEV/UAT and PROD-local verified at %s. Schema SHA256 %s\n' "$head" "$uat_schema"
}
prepare_pair() {
    verify_database
    require_reference
    prod up -d --wait --wait-timeout 120 prod-db
    prod_identity check
    (cd apps/backend && .venv/bin/python -m pytest -q --no-cov \
        tests/integration/database/test_migrations.py::test_fresh_database_reaches_the_single_repository_head \
        tests/integration/database/test_migrations.py::test_chat_upgrade_preserves_existing_account_and_is_replayable)
    local deployed head
    deployed=$(db_sql uat -c 'SELECT version_num FROM dante.alembic_version')
    head=$(repository_head)
    if [[ $deployed != "$head" ]]; then
        backup
    fi
}
# The database can reach its new revision before current.meta is selected.
# Keep the fence across process death. Never remove it from an EXIT trap.
begin_home_transition() {
    local pending="$state/home-update.pending"
    if [[ ! -e $pending && ! -L $pending ]]; then
        mkdir -m 700 -- "$pending"
    fi
    [[ -d $pending && ! -L $pending ]] || fail "Invalid Home transition state."
    sync -- "$state"
}
coordinated_release() {
    migrate_pair coordinated
    activate_release
    [[ -f $state/$build.meta && $state/current.meta -ef $state/$build.meta ]] ||
        fail "Home release selection could not be verified."
    sync -- "$state/$build.meta" "$state"
    rmdir -- "$state/home-update.pending"
    sync -- "$state"
}
migrate_pair() {
    case $1 in
        coordinated) require_home_drain; begin_home_transition ;;
        compatible) require_compatible_home ;;
        *) fail "Unknown migration mode." ;;
    esac
    require_pair_indexes
    compose run --rm --no-deps -T provision </dev/null
    prod run --rm --no-deps -T provision </dev/null
    check_pair
    if [[ $1 == coordinated ]]; then
        require_home_drain
    fi
}
update_pair() {
    export UAT_IMAGE_TAG="db-$(date -u +%Y%m%dT%H%M%SZ)-$$"
    docker build -f infra/uat/Dockerfile -t "dante-uat-api:$UAT_IMAGE_TAG" .
    prepare_pair
    migrate_pair compatible
}
