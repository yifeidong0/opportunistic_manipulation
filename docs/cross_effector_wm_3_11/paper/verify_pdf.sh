#!/usr/bin/env bash
# Read-only verification for this RSS Stage 1 paper, not a venue submission checker.
set -euo pipefail
paper_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
pdf_path="$paper_dir/main.pdf"
pages=$(pdfinfo "$pdf_path" | awk '/^Pages:/ {print $2}')
test "$pages" -eq 6
for page in 1 2 3 4 5; do
  if pdftotext -f "$page" -l "$page" -layout "$pdf_path" - | grep -Eq '^[[:space:]]*R[[:space:]]*EFERENCES[[:space:]]*$'; then
    printf 'Unexpected reference heading on main page %s\n' "$page" >&2
    exit 1
  fi
done
pdftotext -f 6 -l 6 -layout "$pdf_path" - | grep -Eq '^[[:space:]]*R[[:space:]]*EFERENCES[[:space:]]*$'
if grep -Eq 'Overfull|undefined references|Citation .* undefined' "$paper_dir/main.log"; then
  printf 'Inspect unresolved references or overfull boxes in main.log\n' >&2
  exit 1
fi
printf 'PASS: 5 main pages + 1 reference page; no overfull boxes or unresolved citation/reference warnings.\n'
