#!/usr/bin/env bash
# Unpacks every inbox/*.tar.gz over the repository as plain files, then removes the tarballs.
# A tarball holds paths from the repository's root (mallsort/src/…, mallsort/music/…). An optional DELETE file at its
# root lists paths to remove, one per line. Paths that are absolute, climb out with .., or touch .git or .github are
# refused, and nothing is unpacked from that tarball.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
shopt -s nullglob
tarballs=(inbox/*.tar.gz)
[ ${#tarballs[@]} -gt 0 ] || { echo "inbox is empty"; exit 0; }
for t in "${tarballs[@]}"; do
  echo "== $t"
  bad=$(tar -tzf "$t" | grep -E '(^/|(^|/)\.\.(/|$)|^(\./)?\.git(/|$)|^(\./)?\.github(/|$))' || true)
  if [ -n "$bad" ]; then echo "::error::$t has unsafe paths:"; echo "$bad"; exit 1; fi
  if tar -tvzf "$t" | grep -qE '^[lh]'; then echo "::error::$t holds links"; exit 1; fi
  tmp=$(mktemp -d)
  tar -xzf "$t" -C "$tmp" --no-same-owner --no-same-permissions
  if [ -f "$tmp/DELETE" ]; then
    while IFS= read -r p; do
      [ -z "$p" ] && continue
      case "$p" in /*|*..*|.git*|./.git*) echo "::error::refused to delete $p"; exit 1;; esac
      git rm -rq --ignore-unmatch -- "$p"; rm -rf -- "$p"
    done < "$tmp/DELETE"
    rm "$tmp/DELETE"
  fi
  cp -a "$tmp/." .
  rm -rf "$tmp"
  git rm -q -- "$t" 2>/dev/null || rm -f -- "$t"
done
