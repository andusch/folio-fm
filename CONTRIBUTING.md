# Contributing to Folio FM

Folio FM turns a PDF into a local audiobook (m4b). This guide covers setup, the pinned stack every change must respect, and the verification every pull request needs.

## Legal

Contribute only code and documentation. Never commit an uploaded PDF, a generated m4b or wav, a server log, or a verification evidence directory. When you test with a book, use a file you have the legal right to convert, and do not attach it to issues or pull requests.

## Setup

1. Install Python 3.9 to 3.12. Newer versions cannot install `requirements.txt` (kokoro 0.7.8 needs `misaki>=0.7.8`, and misaki requires Python below 3.13).
2. Run `./setup.sh` to create the `folio-fm` conda env on Python 3.12, or run `pip3 install -r requirements.txt` if your `python3` is already 3.9 to 3.12.
3. On macOS run `brew install espeak-ng ffmpeg`.
4. Install Ollama and run `ollama pull qwen3:8b`. Ollama must be running for the clean stage.
5. Start the app with `conda activate folio-fm` and `python3 app.py`, then open http://127.0.0.1:8765.

## The pinned stack

These choices are load-bearing. Change them only with an approved issue.

- The clean pass is locked to `qwen3:8b`. `clean.py` sends the request with `think: false` (no reasoning tokens) and `keep_alive: 0` (the model unloads before TTS starts), and `ALLOWED_MODELS` rejects any other model. Do not change the model, the flags, or the system prompt without an issue.
- `torch==2.8.0` is pinned because kokoro 0.7.8 loads its model with `torch.jit.script`, which newer torch releases removed.
- `kokoro==0.7.8` pins `numpy==1.26.4`, which has no wheels for Python 3.13+.
- `fonttools` must be installed. pypdf imports it at runtime to decode CFF embedded font encodings (`pypdf/_cmap.py`), and without it many real-world PDFs extract as garbled or empty text. It lives in `requirements.txt` because pypdf ships it as an optional extra.
- TTS uses voice `af_heart` at 24000 Hz (`tts.py`). Chunk audio is cached by sha256 of voice + model + text, so identical chunks are never synthesized twice.

## Verification

Prove every change against the running app before claiming it works.

1. Run `python3 -c "import app, db, worker, pipeline, extract, clean"` from the repo root. It must exit 0.
2. Run `bash .agents/skills/verify-folio-fm/helpers/drive.sh <run-id>` from the repo root. It launches the app, drives a real upload over HTTP, and writes evidence to `.agents/skills/verify-folio-fm/evidence/<run-id>/`.
3. Read the final status in that evidence directory. The job must reach `done`, and the download must match `data/jobs/<id>/book.m4b`.

Keep evidence local. The evidence directory is gitignored; never commit it.

## Code style

- Plain Python standard library plus Flask. Add no new dependency without an issue that explains why.
- Keep the job pipeline stages in `extract.py`, `clean.py`, `tts.py`, and `stitch.py` skippable: each stage must detect its existing output and return without redoing work, so restarts stay cheap.
- Log through the `folio.*` loggers with the job id in every line.
- Keep HTTP routes in `app.py` thin; status lives on the job row in `data/jobs.db`.

## Workflow

1. Open an issue first for features, model changes, and dependency changes. Bug fixes can go straight to a pull request.
2. Keep pull requests small: one change each, described in the template in `.github/PULL_REQUEST_TEMPLATE.md`.
3. Before pushing, run `git status --ignored` and confirm the diff contains no `data/` files, PDFs, m4b or wav files, logs, or evidence directories, and no absolute paths from your machine.
