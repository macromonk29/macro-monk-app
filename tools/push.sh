#!/bin/sh
# Commit and push data.json (run from the repo root). Retries if another agent pushed first.
set -e
git add data.json slides 2>/dev/null || git add data.json; git add -u slides 2>/dev/null || true
git -c user.name="Macro Monk agents" -c user.email="agents@macromonk.local" commit -m "Nightly data update" || { echo "nothing to commit"; exit 0; }
for i in 1 2 3 4; do
  git pull --rebase origin main -q || true
  if git push origin HEAD:main; then exit 0; fi
  sleep 5
done
exit 1
