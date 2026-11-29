# Phase 3.11 documentation handoff

Prepared 2026-11-17. This handoff creates instructions and a proposed-method paper; it does not start the research run.

- [Claude execution instructions](CLAUDE_INSTRUCTIONS_311.md): canonical autonomous plan, minimum 20 active research hours, coverage-first gates, shared edge/second-tip repertoire, matched collection, 47-tool ID/OOD evaluation and statistical controls.
- [Readable paper draft](paper/PAPER_SKETCH_311.md): English manuscript companion.
- [Compiled RSS-format paper](paper/main.pdf): five pages of main content plus one page of references; no experiment section.
- [LaTeX entry point](paper/main.tex): modular sources following the Phase 3.10 organization and exact user title.

To hand off to Claude: ask it to read `AGENTS.md`, `CLAUDE.md` and `docs/cross_effector_wm_3_11/CLAUDE_INSTRUCTIONS_311.md`, then execute the plan. The minimum 20-hour clock starts when execution begins, not when these documents were written.

## Draft scope

The paper describes the proposed Phase 3.11 method, not implemented/validated results. It deliberately omits an experiment/setup/results section. Detailed validation is specified in the execution instructions. Phase 3.10 results are evidence motivating the plan, not Phase 3.11 measurements. No historical experiment files were modified for this handoff.

## RSS format and provenance

The [RSS 2027 author FAQ](https://roboticsconference.org/information/author-faq/) and [call for papers](https://roboticsconference.org/information/cfp/) were checked on 2026-11-17. Stage 1 permits up to five pages of technical content plus one reference page, with incomplete experiments allowed. The draft preserves Phase 3.10's title/narrative/modular organization, but replaces its custom article formatting with the [official RSS LaTeX template](https://roboticsconference.org/docs/paper-template-latex.tar.gz).

The vendored `paper/IEEEtran.cls` is unchanged from that archive. SHA-256:

```text
template archive: ffc8b8053bd218ba9be4c93a569de4c2f36c7f70ae8d2245c747611bed697271
IEEEtran.cls:     d63d4bf27f29603a733d06e27ba5fbb40488acf9d1d696354a88b886758f70a7
```

Build from the paper directory:

```bash
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```

The paper uses official class fonts/layout without margin or spacing overrides, anonymous author information and empty author metadata. No invented paper ID, page numbers, acknowledgments, draft watermark, experimental outcomes or project-site links are included. A real paper ID and any updated venue requirements must be addressed before submission. References are bibliographic citations, not external supplementary material.

## Validation notes

- The LaTeX build and reference resolution were checked; the PDF contains six letter-size pages, with references beginning on page 6.
- The writing skill's active convention checks were run; project-specific vocabulary checks without configuration are not claimed as tested.
- Its generic page-audit script does not recognize the official template's extracted small-cap `R EFERENCES` heading, so it incorrectly counts the reference page as main text. The phase-local [verification script](paper/verify_pdf.sh) checks the RSS heading explicitly without modifying the shared skill.
- Markdown does not have fixed page layout. `main.pdf`, not Markdown length, defines the five-page deliverable.
- Template download, document builds and previews are the only jobs run for this handoff. No simulation, data collection or training was launched.
