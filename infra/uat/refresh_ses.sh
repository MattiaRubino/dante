#!/usr/bin/env bash
# Only publish the dedicated IAM user's short-lived SDK credentials in tmpfs.
set -euo pipefail
umask 077
export PATH="$HOME/.local/bin:/usr/bin:/bin" AWS_PAGER=""
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN AWS_DEFAULT_PROFILE AWS_PROFILE
root=/run/user/$(id -u)
[[ $(findmnt -no FSTYPE "$root") == tmpfs ]]
directory="$root/dante-uat-mail"
mkdir -p "$directory"
[[ ! -L $directory && $(stat -c %u:%a "$directory") == "$(id -u):700" ]]
profile=(--profile dante-uat --region eu-west-3)
user=$(aws configure get login_session --profile dante-uat)
shopt -s nocasematch
[[ $user =~ ^arn:aws:iam::[0-9]{12}:user/[a-z0-9_-]*dante[a-z0-9_-]*uat[a-z0-9_-]*$ ]]
shopt -u nocasematch
[[ $(aws sts get-caller-identity "${profile[@]}" --query Arn --output text) == "$user" ]]
tmp=$(mktemp "$directory/session.XXXXXXXX")
trap 'unlink "$tmp" 2>/dev/null || true' EXIT
aws configure export-credentials "${profile[@]}" --format process > "$tmp"
python3 -I - "$tmp" <<'PY'
import datetime, json, sys
with open(sys.argv[1]) as source:
    data = json.load(source)
if not all(data.get(key) for key in ("SessionToken", "AccessKeyId", "SecretAccessKey", "Expiration")):
    sys.exit("Temporary credentials required")
if datetime.datetime.fromisoformat(data["Expiration"]) <= datetime.datetime.now(datetime.UTC):
    sys.exit("Expired UAT session")
PY
mv -fT "$tmp" "$directory/current"
