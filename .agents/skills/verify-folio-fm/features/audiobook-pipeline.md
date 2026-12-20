# Audiobook pipeline

The pipeline journey takes an uploaded PDF through extraction and narration cleaning, visible as files under `data/jobs/<id>/` and a terminal job status.

## Sub-features

- `extract-chapters` writes `chapters/NN.txt` and `chapters.json`, and sets `chapters_total` on the job row.
- `clean-narration` writes `cleaned/NN.txt` per chapter via Ollama.
- `job-terminal` the job reaches `done`, or `error` with a readable message on failure.

## How to get to it (user POV)

- Upload a PDF on the home page and watch its job page until the status settles.

## Driving it with curl

Preconditions:

- The app is healthy per SKILL.md Doctor.
- Ollama answers on `http://localhost:11434` with `qwen3:8b` pulled. Check with `curl -s http://localhost:11434/api/tags`.
- A sample PDF with an outline exists, from `helpers/make_sample_pdf.py`.

- **Run the journey.** Upload the sample PDF, then poll `GET /jobs/<id>` until `Status: done` or `Status: error`. Capture each poll.
- **Confirm extraction.** Run `ls data/jobs/<id>/chapters/` and `cat data/jobs/<id>/chapters.json`. Expect one text file per outline chapter and a JSON list with titles and page ranges.
- **Confirm cleaning.** Run `ls data/jobs/<id>/cleaned/` and check the files are non-empty and contain no `<think` tags. Run `curl -s http://localhost:11434/api/ps` and expect no loaded models, because the clean pass unloads qwen3.
- **Confirm the row.** Run `python3 -c "import db; print(dict(db.get_job('<id>')))"`. Expect `status` done and `chapters_total` equal to the chapter count.

## Gotchas

- The TTS and stitching stages (tickets T04 and T05) are not implemented yet. Do not assert on audio files, chunk rows, or an m4b. The journey ends at cleaned text and status done.
- Without Ollama the job ends in `error` at cleaning. Report that as an unmet precondition, not as an app failure.
- The sample PDF is tiny, so the whole journey finishes in well under a minute on a local qwen3:8b.
