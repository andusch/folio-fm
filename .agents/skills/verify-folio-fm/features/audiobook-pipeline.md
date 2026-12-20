# Audiobook pipeline

The pipeline journey takes an uploaded PDF all the way to a downloadable m4b, visible as files under `data/jobs/<id>/`, chunk progress on the job page, and a terminal job status.

## Sub-features

- `extract-chapters` writes `chapters/NN.txt` and `chapters.json`, and sets `chapters_total` on the job row.
- `clean-narration` writes `cleaned/NN.txt` per chapter via Ollama and unloads the model afterwards.
- `speak-chunks` synthesizes cleaned text into cached wavs, writes `chunks.json` and chunk rows, and updates `Progress: n/n` live.
- `stitch-m4b` concats the wavs with ffmpeg into `data/jobs/<id>/book.m4b` with chapter markers and sets `output_path`.
- `job-terminal` the job reaches `done`, or `error` with a readable message on failure.

## How to get to it (user POV)

- Upload a PDF on the home page and watch its job page until the status settles at `done`. The download link lives at `/jobs/<id>/download` (see download-audiobook.md).

## Driving it with curl

Preconditions:

- The app is healthy per SKILL.md Doctor.
- Ollama answers on `http://localhost:11434` with `qwen3:8b` pulled. Check with `curl -s http://localhost:11434/api/tags`.
- Kokoro and soundfile are installed (`pip3 install -r requirements.txt`), espeak-ng from brew, and ffmpeg is resolvable (`shutil.which` or `/opt/homebrew/bin/ffmpeg`).
- A sample PDF with an outline exists, from `helpers/make_sample_pdf.py`.

- **Run the journey.** Upload the sample PDF, then poll `GET /jobs/<id>` until `Status: done` or `Status: error`. Capture each poll. During the speaking stage the page shows `Progress: n/n` climbing.
- **Confirm extraction.** Run `ls data/jobs/<id>/chapters/` and `cat data/jobs/<id>/chapters.json`. Expect one text file per outline chapter and a JSON list with titles and page ranges.
- **Confirm cleaning.** Run `ls data/jobs/<id>/cleaned/` and check the files are non-empty and contain no `<think` tags. Run `curl -s http://localhost:11434/api/ps` and expect no loaded models, because the clean pass sets `keep_alive: 0`.
- **Confirm TTS.** Run `cat data/jobs/<id>/chunks.json` and check each `audio_path` under `data/tts_cache/` exists with duration greater than zero, read with `python3 -c "import soundfile; print(soundfile.info('PATH').duration)"`. Query the chunk rows with `python3 -c "import sqlite3; c=sqlite3.connect('data/jobs.db'); print(c.execute('SELECT idx,status,text_hash FROM chunks WHERE job_id=? ORDER BY idx', ('<id>',)).fetchall())"`.
- **Confirm stitching.** Run `/opt/homebrew/bin/ffprobe -v error -show_entries format=duration -show_entries chapter=start_time:chapter_tags=title -of json data/jobs/<id>/book.m4b`. Expect duration greater than zero and one chapter per `chapters.json` entry with matching titles.
- **Confirm the row.** Run `python3 -c "import db; print(dict(db.get_job('<id>')))"`. Expect `status` done, `chapters_total` equal to the chapter count, `chunks_done` equal to `chunks_total`, and `output_path` pointing at the m4b.

## Gotchas

- Without Ollama the job ends in `error` at cleaning. Report that as an unmet precondition, not as an app failure.
- The Ollama cleaner is stochastic, so re-uploading the same PDF can produce slightly different cleaned text and therefore different chunk hashes. See tts-cache.md for what that means for cache hits.
- The sample PDF is tiny, so the whole journey takes well under a minute on CPU.
- ffprobe is at `/opt/homebrew/bin/ffprobe` unless ffmpeg is on PATH.
