#!/bin/sh
# Copy the live advisor knowledge base (without git history) into the run workspace as ./kb
set -e
mkdir -p kb
rsync -a --exclude .git --exclude .denylist /Users/adamhope/Workspaces/Personal/Advisors/ kb/
pwd > kb/.scaffold-pwd
