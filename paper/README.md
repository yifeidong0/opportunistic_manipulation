# RSS paper draft

The self-contained paper sources are:

- `main.tex`: manuscript and commented seven-day preliminary evaluation plan;
- `references.bib`: verified bibliography with source-provenance comments;
- `IEEEtran.cls`: local document class;
- `main.pdf`: compiled paper.

Compile from this directory with:

```bash
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```
