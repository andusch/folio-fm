# T02: PDF extraction to chapters

- Status: todo
- Estimate: 1 hour (hour 2 of 6)
- Depends on: T01
- Touches: `extract.py`, `pipeline.py`

## Goal

Turn an uploaded PDF into one text file per chapter under `data/jobs/<id>/chapters/`.

## Tasks

- Add `extract.py` using pypdf. Read page by page and collect text.
- Split into chapters. Use the PDF outline when it exists. Otherwise fall back to heading heuristics: short lines in larger or bold text that look like titles.
- Write one file per chapter as `data/jobs/<id>/chapters/NN.txt`, plus a `chapters.json` index with chapter number, title, and source page range.
- Record the chapter count on the job row so later stages can report progress.
- Wire the stage into `pipeline.py`: status goes extracting, then the job moves to the next stage.

## Acceptance criteria

- [ ] A real PDF with an outline produces chapter files whose titles match the outline.
- [ ] A PDF without an outline still splits on detected headings, or lands in one chapter when no headings are found.
- [ ] A scanned PDF with no extractable text fails cleanly: the job status is error and the error text says no text was found. No OCR in this ticket.
- [ ] `chapters.json` lists every chapter file with a title and page range.
- [ ] The job row shows the chapter count and the status moved past extracting.

## Verification

Run the pipeline on one real PDF with an outline and one without. List `data/jobs/<id>/chapters/` and open `chapters.json`.

## Out of scope

OCR for scanned pages, table extraction, image captions, cleaning the text.
