#!/bin/sh
# Copy the configured advisor knowledge base (without git history) into the run workspace as ./kb
set -e
mkdir -p kb
# Eval runs get a fresh HOME, so read the config from the real one.
REAL_HOME=$(eval echo "~$(id -un)")
KB="${ADVISORS_HOME:-$(cat "$REAL_HOME/.config/advisors/home" 2>/dev/null)}"
[ -f "$KB/manifest.yaml" ] || { echo "no advisor KB at '$KB': run /advisors-setup" >&2; exit 1; }
rsync -a --exclude .git --exclude .denylist "$KB/" kb/
pwd > kb/.scaffold-pwd
