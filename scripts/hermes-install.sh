#!/usr/bin/env bash
# Install or move the Hermes checkout to a given revision and sync its venv.
#   hermes-install.sh <rev> <prefix> [extras...]
# <rev> may be a commit, tag or branch. Prints the resolved commit on stdout.
set -euo pipefail

rev="$1"
prefix="$2"
shift 2
extras=("$@")
dir="$prefix/hermes"
url="https://github.com/NousResearch/hermes-agent.git"
python="${PYTHON:-3.14}"

log() { printf '%s\n' "$*" >&2; }

if ! command -v uv >/dev/null; then
    log "uv not found on PATH"
    exit 1
fi

if [ ! -d "$dir/.git" ]; then
    log "cloning hermes-agent into $dir"
    mkdir -p "$prefix"
    git clone --quiet --filter=blob:none --no-checkout "$url" "$dir"
fi

log "fetching $rev"
git -C "$dir" fetch --quiet --filter=blob:none origin "$rev"
commit="$(git -C "$dir" rev-parse FETCH_HEAD)"
git -C "$dir" -c advice.detachedHead=false checkout --quiet --detach "$commit"

extra_args=()
for e in "${extras[@]}"; do extra_args+=(--extra "$e"); done

# --frozen: the upstream lockfile decides every version. Its supported
# environments start at Python 3.14, and it uses relative exclude-newer
# windows, which old uv (0.8.x) cannot parse.
log "syncing venv (python $python)"
(cd "$dir" && uv sync --quiet --frozen --python "$python" "${extra_args[@]}" >&2)

# `uv sync` prunes whatever the lockfile does not name, and that includes the Python
# packages Hermes installed for enabled plugins: it records those as pm "members" in
# $HERMES_HOME/installs/<id>/facts.json, never in uv.lock. Without this step the venv
# comes back correct for Hermes and quietly missing every plugin dependency, and the
# plugin then fails to load without saying why. `hermes pm repair` rebuilds the
# recorded set without changing its graph. Upstream re-applies deps after its own
# `hermes update`, which this repo deliberately does not use (README: use `make pin-hermes`).
#
# Not fatal: `make check` is the gate that proves each plugin loads, and `make pin-hermes`
# rolls back on a failed check — whereas aborting here would also abort that rollback.
# HERMES_HOME must be the profile home; repairing against the default ~/.hermes would
# record this install's dependency state in the wrong place.
if [ -z "${HERMES_HOME:-}" ]; then
    log "HERMES_HOME unset: skipping plugin dependency repair (plugins may fail to load)"
elif ! (cd "$dir" && .venv/bin/hermes pm repair >&2); then
    log "hermes pm repair failed: plugin dependencies may be missing; see make check"
fi

echo "$commit"
