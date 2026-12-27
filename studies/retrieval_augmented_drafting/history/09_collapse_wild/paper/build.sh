#!/bin/sh
# Build paper draft 1: convert the figures to PDF, compile with tectonic, and
# regenerate the Markdown copy from the LaTeX source.
#
# Run from this folder:  sh build.sh
# Needs: Google Chrome (for SVG to PDF), tectonic, pandoc.
set -e
cd "$(dirname "$0")"

FIGS="fig08_archive_threats fig09_bio_rates fig14_windows fig15_worked_example fig16_rewrite_grounding fig17_rule_a_simulation fig18_states"

mkdir -p figures
fig_tmp=$(mktemp -d "${TMPDIR:-/tmp}/draft-figures.XXXXXX")
trap 'rm -rf "$fig_tmp"' 0
set --
for f in $FIGS; do
  cp "../images/$f.svg" "$fig_tmp/$f.svg"
  set -- "$@" "$fig_tmp/$f.svg"
done
python3 svg_to_pdf.py "$@"
for f in $FIGS; do
  cp "$fig_tmp/$f.pdf" "figures/$f.pdf"
done

tectonic --keep-logs --keep-intermediates paper_draft_1.tex

# Report overfull boxes and the page on which the main text ends.
grep -c "Overfull" paper_draft_1.log | sed 's/^/overfull boxes: /' || true
grep -A1 "Overfull" paper_draft_1.log | head -40 || true
grep "end-of-main" paper_draft_1.aux | sed 's/.*{{[^}]*}{\([0-9]*\)}.*/main text ends on page \1/' || true

# Markdown copy, generated from the LaTeX source (needs pandoc and the .aux file).
python3 make_md.py
echo "built paper_draft_1.pdf and paper_draft_1.md"
