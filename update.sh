#!/bin/bash
# Safely update the heating agent from Git using fast-forward only, check Python syntax,
# restart services and check health; restore the previous commit on failure.
# Local files (config.env, *.db, profil.json, cf_token, backup/ ...) are untracked, so they are not modified.
# Usage: update.sh [--dry-run] [--ref <ref>] [directory]
#   --dry-run    show what would change only (fetch, log, diff --stat); make no changes
#   --ref <ref>  update target, e.g. origin/main or tag v2.12.0 (defaults to the current branch upstream)
#   directory      installation (defaults to $KURENIE_DIR or /opt/kurenie)
set -euo pipefail
export GIT_PAGER=cat

SERVICES=(kurenie-collector kurenie-monitor kurenie-web kurenie-agent)
HTTP_OK='
import sys, urllib.request, urllib.error
try:
    import json
    from common import load_cfg
    port = int(load_cfg().get("WEB_PORT", 80))
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/auth", timeout=5) as r:
        if r.status != 200 or "logged_in" not in json.load(r):
            sys.exit(1)
except urllib.error.HTTPError as e:
    sys.exit(1)
except Exception:
    sys.exit(1)
'

usage() {
    echo "Usage: update.sh [--dry-run] [--ref <ref>] [directory]"
    echo "  --dry-run    show what would change only; make no changes"
    echo "  --ref <ref>  update target (e.g. origin/main, v2.12.0); defaults to the upstream branch"
    echo "  directory      installation directory, defaults to \$KURENIE_DIR or /opt/kurenie"
}

DRY=0
REF=""
K=""
while [ $# -gt 0 ]; do
    case "$1" in
        --dry-run) DRY=1; shift ;;
        --ref)
            if [ $# -lt 2 ]; then echo "ERROR: --ref requires a value." >&2; exit 2; fi
            REF="$2"; shift 2 ;;
        --ref=*) REF="${1#--ref=}"; shift ;;
        -h|--help) usage; exit 0 ;;
        -*) echo "ERROR: unknown option $1" >&2; usage >&2; exit 2 ;;
        *) K="$1"; shift ;;
    esac
done
K="${K:-${KURENIE_DIR:-/opt/kurenie}}"

cd "$K" 2>/dev/null || { echo "ERROR: directory $K does not exist." >&2; exit 1; }
TOP=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "ERROR: $K is not a Git repository." >&2; exit 1; }
if [ "$TOP" != "$(pwd -P)" ]; then
    echo "ERROR: $K is not the Git repository root ($TOP)." >&2
    exit 1
fi

# Changed tracked files would be overwritten by updating or reverting, so stop here.
if [ -z "${KURENIE_LOCK_FD:-}" ]; then
    exec 9>"$(git rev-parse --git-path kurenie-update.lock)"
    flock -n 9 || { echo "Another update is in progress." >&2; exit 1; }
fi
DIRTY=$(git status --porcelain --untracked-files=no)
if [ -n "$DIRTY" ]; then
    echo "ERROR: $K contains changed tracked files (the update would overwrite them):" >&2
    echo "$DIRTY" >&2
    exit 1
fi

if [ -z "$REF" ]; then
    REF=$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null) || {
        echo "ERROR: current branch has no upstream; specify a target with --ref <ref>." >&2
        exit 1
    }
fi

OLD=$(git rev-parse HEAD)
OLD_VER=$(git show "$OLD:VERSION" 2>/dev/null || echo "?")

echo "Fetching changes (git fetch)..."
if [ -n "${KURENIE_PINNED:-}" ]; then
    [[ "$REF" =~ ^[0-9a-f]{40}$ && "$REF" = "$KURENIE_PINNED" ]] || exit 2
elif ! git fetch --tags --quiet; then
    echo "ERROR: git fetch failed (network or repository access)." >&2
    exit 1
fi

NEW=$(git rev-parse --verify --quiet "$REF^{commit}") || { echo "ERROR: ref '$REF' does not exist." >&2; exit 1; }
NEW_VER=$(git show "$NEW:VERSION" 2>/dev/null || echo "?")

if [ "$NEW" = "$OLD" ]; then
    echo "Already up to date: commit ${OLD:0:7}, version $OLD_VER (target $REF)."
    exit 0
fi
if ! git merge-base --is-ancestor "$OLD" "$NEW"; then
    echo "ERROR: $REF is not a fast-forward from commit ${OLD:0:7} (local commits, diverged history or older version)." >&2
    echo "Stopped; no changes were made." >&2
    exit 1
fi

if [ "$DRY" -eq 1 ]; then
    echo "=== Preview (--dry-run), no changes will be made ==="
    echo "Version: $OLD_VER → $NEW_VER (commit ${OLD:0:7} → ${NEW:0:7})"
    echo "New commits:"
    git log --oneline "$OLD..$NEW"
    echo "Changes:"
    git diff --stat "$OLD" "$NEW"
    exit 0
fi

if [ "$(id -u)" -ne 0 ]; then
    echo "ERROR: the update must run as root (systemd services)." >&2
    exit 1
fi

stav_sluzieb() {  # returns 1 if any service is down
    local s rc=0
    for s in "${SERVICES[@]}"; do
        if systemctl is-active --quiet "$s"; then
            echo "  OK   $s"
        else
            echo "  FAIL  $s"
            rc=1
        fi
    done
    return $rc
}

# Roll back to the previous commit. Pass restart if the new services already started.
vrat() {
    echo "Restoring commit ${OLD:0:7} (version $OLD_VER)..." >&2
    if ! git reset --hard --quiet "$OLD"; then
        echo "CRITICAL: restore failed; run manually: cd $K && git reset --hard $OLD" >&2
        exit 1
    fi
    if [ "${1:-}" = restart ]; then
        echo "Restarting services with the previous version..." >&2
        systemctl restart "${SERVICES[@]}" || echo "WARNING: service restart after restore failed, check manually." >&2
        sleep 5
        stav_sluzieb >&2 || true
    fi
    echo "Update failed; installation restored to ${OLD:0:7}." >&2
    exit 1
}

echo "Updating from $OLD_VER (${OLD:0:7}) to $NEW_VER (${NEW:0:7})..."
if ! git merge --ff-only --no-overwrite-ignore --quiet "$NEW"; then
    echo "ERROR: git merge --ff-only failed (see message above)." >&2
    exit 1
fi

echo "Checking Python syntax (py_compile)..."
mapfile -d '' -t PY < <(git ls-files -z -- '*.py')
if [ "${#PY[@]}" -gt 0 ] && ! python3 -m py_compile "${PY[@]}"; then
    echo "ERROR: syntax error in the new version." >&2
    vrat
fi

echo "Restarting services: ${SERVICES[*]}"
if ! systemctl restart "${SERVICES[@]}"; then
    echo "ERROR: service restart failed." >&2
    vrat restart
fi

echo "Waiting 5 s, then checking services and http://127.0.0.1/ ..."
sleep 5
PROBLEMY=0
stav_sluzieb || PROBLEMY=1
HTTP_READY=0
for attempt in 1 2 3 4 5; do
    if python3 -c "$HTTP_OK"; then HTTP_READY=1; break; fi
    sleep 2
done
if [ "$HTTP_READY" = 1 ]; then
    echo "  OK   http://127.0.0.1/"
else
    echo "  FAIL  http://127.0.0.1/ is not responding"
    PROBLEMY=1
fi
if [ "$PROBLEMY" -ne 0 ]; then
    echo "ERROR: the new version failed to start." >&2
    vrat restart
fi

echo "Update complete $OLD_VER → $NEW_VER (commit ${OLD:0:7} → ${NEW:0:7})."
echo "Changes:"
git log --oneline "$OLD..$NEW"
