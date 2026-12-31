#!/usr/bin/env bash
# Run from WSL. Keep all mutable state outside the source checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/share/fnm/aliases/default/bin:$HOME/.local/share/pnpm/bin:$PATH"
export DANTE_UAT_UID="$(id -u)" DANTE_UAT_GID="$(id -g)"
state="$HOME/.local/share/dante/uat"
keys="$HOME/.config/dante/secrets/uat/app"
volume=dante-uat-tunnel_uat-pg
base_project=(docker compose --env-file /dev/null -p dante-uat-tunnel
    -f infra/compose/uat-tunnel.yaml -f infra/compose/uat.yaml)
ses="$HOME/.config/dante/secrets/uat/ses"
export DANTE_CHECK_SES=0
if [[ -f $ses/enabled ]]; then
    base_project+=(-f infra/compose/uat-ses.yaml)
    export DANTE_CHECK_SES=1
elif [[ -f $ses/session-enabled ]]; then
    base_project+=(-f infra/compose/uat-ses-session.yaml)
    export DANTE_CHECK_SES=session
fi
chat_flag="$HOME/.config/dante/secrets/uat/chat-enabled"
export DANTE_CHECK_CHAT=0
if [[ -f $chat_flag ]]; then
    [[ ! -L $chat_flag && $(stat -c %u:%a "$chat_flag") == "$DANTE_UAT_UID:600" ]] || exit 1
    base_project+=(-f infra/compose/uat-chat.yaml)
    export DANTE_CHECK_CHAT=1
fi
project=("${base_project[@]}")
compose() { "${project[@]}" "$@"; }
umask 077
mkdir -p "$state"
exec 9>"$state/lock"
flock -n 9 || exit 1
check_gateway() {
    compose exec -T api python - < infra/uat/check_gateway.py
}
fail() { echo "$1" >&2; exit 1; }
select_google() {
    export UAT_GOOGLE_CLIENT_ID="$1"
    project=("${base_project[@]}")
    if [[ -n $1 ]]; then
        [[ $1 =~ ^[0-9]+-[a-zA-Z0-9_-]+\.apps\.googleusercontent\.com$ ]] ||
            fail "Expected a Google Web client ID only."
        project+=(-f infra/compose/uat-google.yaml)
    fi
}
metadata=()
if [[ -f $state/current.meta ]]; then
    mapfile -t metadata < "$state/current.meta"
fi
select_google "${metadata[3]:-}"
require_volume() {
    docker volume inspect "$volume" >/dev/null ||
        fail "UAT volume missing or Docker unavailable. Check Docker context and restore the original volume."
}
verify_database() {
    local db_id mounted
    mounted=$(docker inspect --format '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql"}}{{.Name}}{{end}}{{end}}' "$(compose ps -q uat-db)")
    [[ $mounted == "$volume" ]] || fail "Unexpected UAT database mount."
    db_id=$(compose exec -T uat-db psql -XAt -v ON_ERROR_STOP=1 -U postgres -d dante_uat \
        -c 'SELECT system_identifier FROM pg_control_system()' </dev/null)
    [[ $db_id =~ ^[0-9]+$ ]] || fail "Cannot identify UAT database."
    if [[ ! -e $state/cluster-id ]]; then
        [[ ! -e $prod_state/cluster-id ]] || fail "Missing DEV/UAT identity for paired databases."
        (set -C; printf '%s\n' "$db_id" > "$state/cluster-id")
    fi
    [[ $(<"$state/cluster-id") == "$db_id" ]] || fail "UAT cluster changed. Check volume and keys before proceeding."
}
check_stack() {
    local -a ids
    mapfile -t ids < <(compose ps -q)
    python3 -I infra/uat/check_runtime.py "${ids[@]}"
    verify_database
    check_gateway
}
backup() (
    verify_database
    mkdir -p "$state/backups"
    [[ ! -L $state/backups && $(stat -c %u:%a "$state/backups") == "$DANTE_UAT_UID:700" ]] ||
        fail "Unsafe backup directory."
    tmp=$(mktemp "$state/backups/uat-$(date -u +%Y%m%dT%H%M%SZ).XXXXXXXX")
    trap 'unlink "$tmp"' EXIT
    compose exec -T uat-db pg_dump -U postgres -Fc -d dante_uat </dev/null > "$tmp"
    compose exec -T uat-db pg_restore --exit-on-error --file=/dev/null < "$tmp"
    ln "$tmp" "$tmp.dump"
    printf 'Verified manual archive: %s\n' "$tmp.dump"
)
# shellcheck source=infra/uat/databases.sh
source infra/uat/databases.sh
[[ $# == 1 ]] || fail "Expected one UAT action."
if [[ -e $state/home-update.pending || -L $state/home-update.pending ]]; then
    case $1 in
        update|status|stop|backup|db-check) ;;
        *) fail "Incomplete Home transition. Repeat the coordinated update with bash tooling/uat.sh update." ;;
    esac
fi
case ${1:-} in
    db-init) require_volume; init_reference; update_pair; exit ;;
    db-update)
        require_volume
        require_reference
        compose up -d --no-recreate --wait --wait-timeout 120 uat-db
        update_pair
        exit ;;
    db-check) check_pair; exit ;;
    stop)
        compose down
        if systemctl --user is-active --quiet dante-uat-mail.timer; then
            systemctl --user stop dante-uat-mail.timer dante-uat-mail.service
        fi
        exit ;;
    status) compose ps --all; exit ;;
    check) check_stack; exit ;;
    backup) backup; exit ;;
    start|update) require_volume ;;
    build|init) ;;
    *) echo "Usage: bash tooling/uat.sh {init|build|start|update|check|backup|status|stop|db-init|db-update|db-check}" >&2; exit 2 ;;
esac
build_release() {
    select_google "${DANTE_UAT_GOOGLE_CLIENT_ID-$UAT_GOOGLE_CLIENT_ID}"
    revision=$(git rev-parse HEAD)
    out=$(mktemp -d "$state/web.XXXXXXXX")
    build="uat-$(date -u +%Y%m%dT%H%M%SZ)-${out##*.}"
    docker build -f infra/uat/Dockerfile -t "dante-uat-api:$build" .
    require_home_reader "$build"
    if [[ -n $UAT_GOOGLE_CLIENT_ID ]]; then
        docker run --rm --read-only --cap-drop ALL --security-opt no-new-privileges \
            "dante-uat-api:$build" check-google </dev/null
    fi
    (
        cd apps/web
        env -i PATH="$PATH" HOME="$HOME" VITE_DANTE_ENV=uat VITE_DANTE_RELEASE_SHA="$revision" \
            VITE_DANTE_BUILD_ID="$build" VITE_DANTE_OBSERVABILITY_ENABLED=false \
            VITE_DANTE_GOOGLE_CLIENT_ID="$UAT_GOOGLE_CLIENT_ID" \
            UAT_OUT="$out" node --input-type=module -e '
                import {build} from "vite";
                await build({mode:"uat",envFile:false,build:{outDir:process.env.UAT_OUT,sourcemap:false}})
            '
    )
    test -s "$out/index.html"
    printf '%s\n%s\n%s\n%s\n' "$revision" "$build" "${out##*/}" "$UAT_GOOGLE_CLIENT_ID" > "$state/$build.meta"
}
activate_release() {
    ln -sfnT "$state/$build.meta" "$state/current.meta"
}
if [[ $1 == build ]]; then
    [[ -z $(compose ps -q) ]] || fail "Use update while UAT is running."
    build_release
    activate_release
    exit
fi
[[ ${#metadata[@]} -ge 2 ]] || fail "Run bash tooling/uat.sh build first."
export UAT_REVISION="${metadata[0]}" UAT_BUILD="${metadata[1]}"
# The first PC release used a fixed API tag and a web symlink.
export UAT_WEB_DIR="${metadata[2]:-web}" UAT_IMAGE_TAG=pc
if [[ $UAT_WEB_DIR != web ]]; then
    [[ $UAT_WEB_DIR =~ ^web\.[[:alnum:]]{8}$ ]] || fail "Invalid release directory."
    export UAT_IMAGE_TAG="$UAT_BUILD"
fi
test -s "$state/$UAT_WEB_DIR/index.html" || fail "Missing release. Run bash tooling/uat.sh build first."
# update verifies its new build instead, so a stale image cannot block repair.
if [[ $1 != update ]]; then
    require_home_reader "$UAT_IMAGE_TAG"
fi
token="${keys%/*}/cloudflare-tunnel.token"
for item in "${keys%/*}:700" "$token:600"; do
    path=${item%:*}
    [[ ! -L $path && $(stat -c %u:%a "$path") == "$DANTE_UAT_UID:${item##*:}" ]] || {
        echo "Check UAT token ownership and permissions before starting." >&2
        exit 1
    }
done
[[ -f $token && -s $token ]]
if [[ $1 == init ]]; then
    [[ ! -e $keys && ! -L $keys && ! -e $state/cluster-id ]] || fail "Existing UAT state. Use start."
    volumes=$(docker volume ls -q)
    if grep -Fxq "$volume" <<< "$volumes"; then
        fail "Existing UAT volume. Restore its keys."
    fi
    mkdir -m 700 "$keys"
    for key in admin migrator observer runtime csrf otp pepper; do
        python3 -c 'import secrets; print(secrets.token_urlsafe(32))' > "$keys/$key"
    done
    docker volume create "$volume" >/dev/null
fi
[[ -d $keys && ! -L $keys && $(stat -c %u:%a "$keys") == "$DANTE_UAT_UID:700" ]] ||
    fail "Restore the original UAT keys before starting."
for key in admin migrator observer runtime csrf otp pepper; do
    [[ -s $keys/$key && ! -L $keys/$key && $(stat -c %u:%a "$keys/$key") == "$DANTE_UAT_UID:600" ]]
done
if [[ $DANTE_CHECK_SES == 1 ]]; then
    python3 -I infra/uat/check_ses.py "$ses"
elif [[ $DANTE_CHECK_SES == session ]]; then
    python3 -I infra/uat/check_ses.py "$ses" session
    bash infra/uat/refresh_ses.sh
    if ! systemctl --user is-active --quiet dante-uat-mail.timer; then
        systemd-run --user --unit=dante-uat-mail --on-active=2m --on-unit-active=2m --timer-property=AccuracySec=5s /bin/bash "$PWD/infra/uat/refresh_ses.sh"
    fi
fi
compose config --quiet
check_ses() {
    if [[ $DANTE_CHECK_SES != 0 ]]; then
        compose run --rm --no-deps -T api check-ses </dev/null >/dev/null 2>&1 ||
            fail "SES workload credentials or verified sender check failed."
    fi
}
if [[ $1 == update ]]; then
    verify_database
    build_release
    UAT_IMAGE_TAG="$build" check_ses
    compose run --rm --no-deps -T gateway caddy validate --config /etc/caddy/Caddyfile </dev/null
    prepare_pair
    compose stop cloudflared gateway api
    export UAT_REVISION="$revision" UAT_BUILD="$build" UAT_IMAGE_TAG="$build" UAT_WEB_DIR="${out##*/}"
else
    check_ses
fi
compose up -d --wait --wait-timeout 120 uat-db
verify_database
if [[ $1 == update ]]; then
    coordinated_release
elif [[ $1 == init ]]; then
    compose run --rm --no-deps -T provision
    require_ready_indexes uat
else
    require_reference
    prod up -d --wait --wait-timeout 120 prod-db
    check_pair
fi
compose up -d --wait --wait-timeout 120 api gateway
check_gateway
compose up -d --wait --wait-timeout 60 cloudflared
check_stack
compose ps
