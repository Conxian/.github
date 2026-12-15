#!/usr/bin/env bash
# Verifies the Auto-Backmerge reconcile algorithm against a throwaway repo.
# Mirrors the git steps in .github/workflows/auto-backmerge.yml (the gh PR
# creation/merge is replaced by a direct fast-forward push into the target,
# which is equivalent to merging the backmerge PR with a merge commit).
set -euo pipefail

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
cd "$TMP"

git init -q --bare origin.git
git clone -q origin.git work
cd work
git config user.email test@example.com
git config user.name test

echo base > f && git add f && git commit -qm base
git branch -M main && git push -q -u origin main
git checkout -qb dev && echo d1 >> f && git commit -qam d1 && git push -q -u origin dev
git checkout -qb staged && git push -q -u origin staged

# Simulate the promotion cascade: dev -> staged -> main (merge commits).
git checkout -q staged && git merge -q --no-ff -m "PROMOTION:DEV->STAGED" dev && git push -q origin staged
git checkout -q main && git merge -q --no-ff -m "PROMOTION:STAGED->MAIN" staged && git push -q origin main
git fetch -q origin

fail=0
reconcile() {
  local src="$1" dst="$2"
  if git merge-base --is-ancestor "origin/$src" "origin/$dst"; then return 0; fi
  git checkout -qB "bm-$dst" "origin/$dst"
  git merge -q --no-ff --no-edit -m "backmerge $src->$dst" "origin/$src"
  git push -q origin "bm-$dst:$dst"
  git fetch -q origin
}

check() { git merge-base --is-ancestor "origin/$1" "origin/$2" || { echo "FAIL: $1 not subset of $2"; fail=1; }; }

echo "pre: main<=staged? $(git merge-base --is-ancestor origin/main origin/staged && echo yes || echo NO)"
reconcile main staged
reconcile staged dev

check main staged
check staged dev
[ -z "$(git diff --name-only origin/main origin/dev)" ] || { echo "FAIL: content drift main..dev"; fail=1; }

# Idempotency: a second pass must be a no-op.
reconcile main staged
reconcile staged dev
check main staged
check staged dev

if [ "$fail" -ne 0 ]; then echo "auto-backmerge algorithm: FAILED"; exit 1; fi
echo "auto-backmerge algorithm: PASS (invariant restored, content identical, idempotent)"
