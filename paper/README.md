# RSS paper draft

The self-contained paper sources are:

- `main.tex`: revised manuscript, with replaced prose retained as LaTeX comments;
- `references.bib`: verified bibliography with source-provenance comments;
- `IEEEtran.cls`: local document class;
- `main.pdf`: compiled paper.

The 2026-11-30 revision follows `_RSS_2027__held_object_manipulation (4).pdf`,
which is preserved unchanged, and integrates the method from `main.tex`.
`RSS_2027_sources.zip` contains the editable sources for upload to Overleaf.
See `REVISION_NOTES_20261130.md` for implementation checks and remaining work.

Compile from this directory with:

```bash
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```
