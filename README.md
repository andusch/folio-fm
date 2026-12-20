# Folio FM

Folio FM is a minimal local web app that turns a PDF into an audiobook (m4b): you upload a PDF, it splits the text into chapters, cleans the text for reading aloud with a local Ollama model, synthesizes speech with Kokoro TTS, and stitches the audio into a single m4b file with chapter markers that you download from the job page.

## Requirements

- conda (Miniconda or Anaconda) — on this machine it is `/opt/homebrew/bin/conda`
- Python **3.9–3.12** with the packages from `requirements.txt`. Python 3.13+ cannot install them: `kokoro==0.7.8` requires `misaki>=0.7.8`, and every `misaki>=0.7.5` declares `Requires-Python <3.13` (kokoro also pins `numpy==1.26.4`, which has no 3.13+ wheels). So if your default `python3` is conda base 3.14, `pip3 install -r requirements.txt` fails with `No matching distribution found for misaki>=0.7.8` — use `./setup.sh` below, which creates a dedicated conda env on Python 3.12.
- `torch==2.8.0` is pinned in `requirements.txt` because kokoro 0.7.8 loads its model with `torch.jit.script`, which newer torch releases removed
- On macOS: `brew install espeak-ng ffmpeg` (Kokoro needs espeak-ng for phonemization, stitching needs ffmpeg)
- Ollama running locally with the model pulled: `ollama pull qwen3:8b`

## Run

One-time setup — creates the `folio-fm` conda env (Python 3.12) and installs `requirements.txt` into it with that env's pip. Safe to re-run:

```
./setup.sh
```

Then start the app:

```
conda activate folio-fm
python3 app.py
```

Then open http://127.0.0.1:8765, upload a PDF, and watch the job page. The page polls `/jobs/<id>/status.json` every 2 seconds while the job runs and reloads itself when the job finishes, showing a Download m4b link.

If your default `python3` is already a Python 3.9–3.12 (e.g. `/usr/bin/python3` 3.9 on macOS), you can skip conda and use the classic path instead: `pip3 install -r requirements.txt`, then `python3 app.py`.

## How the pipeline works

1. Upload: the PDF is saved to `data/uploads/<id>.pdf` and a job row is created.
2. Extract (`extract.py`): PDF text is split into chapters using the PDF outline, or heading lines when there is no outline. Chapters are written to `data/jobs/<id>/chapters/`.
3. Clean (`clean.py`): each chapter is sent to Ollama (`qwen3:8b`, `keep_alive: 0` so the model unloads after each call) to rewrite the text for natural speech. Output goes to `data/jobs/<id>/cleaned/`.
4. Speak (`tts.py`): cleaned text is split into chunks and synthesized with Kokoro TTS. Each chunk's audio is cached in `data/tts_cache/<sha256>.wav`, keyed by the hash of voice + model + text, so a chunk is never synthesized twice. Progress is stored on the job row as `chunks_done`/`chunks_total`.
5. Stitch (`stitch.py`): ffmpeg concatenates the chunk wavs into `data/jobs/<id>/book.m4b` with chapter markers from an FFMETADATA file.
6. Download: `GET /jobs/<id>/download` serves the m4b as an attachment.

Machine-readable status is available at `GET /jobs/<id>/status.json` (id, filename, status, chapters_total, chunks_done, chunks_total, error, has_output).

## Where data lives

All runtime data is under `data/` (gitignored):

- `data/uploads/` — uploaded PDFs
- `data/jobs/<id>/` — per-job chapters, cleaned text, chunk manifest, `book.m4b`
- `data/tts_cache/` — synthesized chunk audio, one wav per sha256
- `data/jobs.db` — SQLite database with job and chunk rows

## Resume behavior

Restarting the app is safe: on startup the worker requeues every job that is not `done` or `error`, and each pipeline stage skips artifacts that already exist on disk (chapters, cleaned text, chunk manifest, `book.m4b`). The TTS cache is hash-keyed, so cached audio is never re-synthesized after a restart.

## Tickets

The build is tracked in hourly tickets under `tickets/` (see `tickets/README.md`): T01 skeleton, T02 extract, T03 clean, T04 TTS, T05 stitch, T06 polish.

## Verification

Scripted end-to-end verification lives in `.agents/skills/verify-folio-fm` — drive the real HTTP routes with curl to prove upload, job tracking, and pipeline behavior after changing the app.
