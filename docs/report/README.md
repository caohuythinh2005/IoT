# Report and slides

LaTeX sources and PDFs of the course reports of team T3M (written in Vietnamese).

| Directory | Content |
|---|---|
| [`final/`](final/) | Final report and slides, December 2026 |
| [`midterm/`](midterm/) | Midterm slides, November 2026, kept as presented |
| [`common/`](common/) | Beamer settings, title page and closing slide used by both decks |

## Final

| File | Content |
|---|---|
| [`final/report-final.pdf`](final/report-final.pdf) | Report, built from `report-final.tex` |
| [`final/NhomT3M_Slide.pdf`](final/NhomT3M_Slide.pdf) | Slides, built from `slide-final.tex` |
| `final/report/` | Course information, preface, references and one file per chapter |
| `final/figures/`, `final/assets/` | Diagrams shared by the report and the slides; photos and screenshots |

Build from `docs/report/final/`, three passes each to update the table of contents. The report needs
LuaLaTeX and the TeX Gyre fonts.

```bash
pdflatex -jobname=NhomT3M_Slide slide-final.tex
lualatex report-final.tex
```

- Course, class and instructor: `final/report/course_info.tex` (report) and the top of `final/slide-final.tex` (slides).
- Test results come from the `shipment_history` and `system_logs` tables on 25 December 2026. The 8-hour run
  (28 of 30) was counted by hand.

## Midterm

| File | Content |
|---|---|
| [`midterm/main.pdf`](midterm/main.pdf) | Slides, built from `main.tex` with one file per topic in `slides/` |
| [`midterm/slide_T3M.pdf`](midterm/slide_T3M.pdf) | Earlier 16-page version |
| [`midterm/kich-ban-thuyet-trinh.md`](midterm/kich-ban-thuyet-trinh.md) | Speaker notes |
| [`midterm/checklist.docx`](midterm/checklist.docx) | Course checklist the slides answer |
| `midterm/figures/` | Diagrams and the Python scripts that draw them |

Build from `docs/report/midterm/` with `pdflatex main.tex`, two passes. Both decks use pdfLaTeX with the `vntex`
package. On Overleaf, upload the whole `docs/report/` directory because the decks read `../common/`.
