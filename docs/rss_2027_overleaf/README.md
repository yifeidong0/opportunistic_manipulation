# RSS 2027 Overleaf Draft

This project uses the official RSS 2027 LaTeX template downloaded from:

<https://roboticsconference.org/docs/paper-template-latex.tar.gz>

The paper content was converted from `source/RSS_Draft.md`. The project is
anonymous by default and targets the RSS 2027 Stage 1 format: up to five pages
of main content and exactly one page of references in the submitted PDF.

## Overleaf

1. Upload the ZIP file as a new Overleaf project.
2. Confirm that `main.tex` is selected as the main document.
3. Use the pdfLaTeX compiler.
4. Replace `[add ID]` after OpenReview assigns a paper ID.

## Before submission

- Replace every `TODO` in `main.tex`.
- Add only verified records to `references.bib` and cite them in the text.
- Uncomment the two bibliography lines at the end of `main.tex` after adding
  the verified citations.
- Insert verified results, sample counts, aggregation rules, and uncertainty.
- Keep the submission anonymous: no authors, affiliations, acknowledgments,
  identifying URLs, or identifying PDF metadata.
- Do not change the template's font sizes, margins, spacing, or page geometry.
- Ensure the final Stage 1 PDF has at most five content pages followed by
  exactly one reference page.

The current file is a compilable research draft, not yet a submission-ready
manuscript. In particular, its bibliography and empirical results remain
incomplete.
