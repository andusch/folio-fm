# Folio FM verification map

This directory is the maintained source for verifying the user-facing behavior of Folio FM. Read this index before driving the app, then use the matching feature file as the recipe.

## Baseline preconditions

- Launch the app with `python3 app.py` from the project root and confirm readiness per SKILL.md Launch.
- The app listens on `http://127.0.0.1:8765`. Only one instance may run at a time.
- Drive over plain HTTP with curl. Never drive an instance that was not started by this verification run.
- Generate a sample PDF with `python3 .agents/skills/verify-folio-fm/helpers/make_sample_pdf.py /tmp/verify-sample.pdf`.
- Dependencies are installed with `pip3 install -r requirements.txt` (flask, pypdf, kokoro, soundfile) plus espeak-ng from brew, which Kokoro needs for phonemization.
- The full pipeline needs Ollama answering on `http://localhost:11434` with model `qwen3:8b` pulled. Without it, jobs fail in the cleaning stage with an unreachable error.

## Driving conventions

- Start every recipe from the baseline state unless its preconditions say otherwise.
- Use the route paths and the literal strings `Status:`, `Progress:`, `Error:` as handles. Do not parse by position.
- Treat every command as literal. Keep the multipart field name `pdf` unchanged.
- Capture the user action and the resulting state, not only the final page.
- Verify side effects (files under `data/`, rows in `data/jobs.db`) next to the visible page.
- Record the feature id and route used with every artifact in `../evidence/<RUN_ID>/`.
- Report an unreachable path with the attempted command and the unmet precondition. Do not report a skipped entry point as verified through a different path.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph describing the user-visible behavior. It then uses exactly four H2 sections in this order.

1. `Sub-features` lists short IDs with one line for each behavior.
2. `How to get to it (user POV)` lists every user entry point.
3. `Driving it with curl` starts with `Preconditions:` and pairs each user action with an exact command and observable result.
4. `Gotchas` lists traps that can waste or invalidate a verification run.

## Features

- [Upload a PDF](./upload-pdf.md) covers successful upload, rejection of a missing file, and the on-disk and database side effects.
- [Job list](./job-list.md) covers the list of jobs on the home page with status and progress.
- [Job detail](./job-detail.md) covers the per-job page, polling to done or error, and the error text.
- [Audiobook pipeline](./audiobook-pipeline.md) covers the end-to-end journey from upload through extraction, cleaning, TTS, and stitching.
- [TTS cache](./tts-cache.md) covers hash-keyed audio caching, cross-job reuse, and resume after a crash mid TTS.
- [Download the audiobook](./download-audiobook.md) covers the m4b download route for finished jobs.
