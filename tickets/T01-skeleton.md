# T01: skeleton, HTTP server, job database, worker stub

- Status: todo
- Estimate: 1 hour (hour 1 of 6)
- Depends on: none
- Touches: `app.py`, `db.py`, `worker.py`, `requirements.txt`

## Goal

Stand up the whole skeleton so an upload flows through to a done job, with the real pipeline still stubbed.

## Tasks

- Flask app with three routes. GET / shows an upload form and the job list. POST /upload saves the PDF. GET /jobs/<id> shows one job with its status and error text.
- SQLite schema in `db.py`. Table `jobs` holds id, filename, status, progress fields, output path, error, created and updated timestamps. Table `chunks` holds job id, index, text hash, status, audio path. The chunks table stays empty until T04.
- One background worker thread. It claims the oldest queued job, runs the stub pipeline, and marks the job done. One job at a time.
- Create the data layout: `data/uploads`, `data/jobs`, `data/tts_cache`, `data/jobs.db`.

## Acceptance criteria

- [ ] `python app.py` is the only command needed to run everything.
- [ ] Uploading a small PDF via the form or curl saves it under `data/uploads` and inserts a queued row in `jobs`.
- [ ] The job list shows the job and its status changes to done within a few seconds.
- [ ] The job detail page shows the status and an empty error field.
- [ ] Restarting the process picks up any job that is not done or error.

## Verification

Upload any small PDF through the browser form or with curl. Confirm the row in `jobs` moves from queued to done and the file exists on disk.

## Out of scope

Real PDF extraction, Ollama, TTS, ffmpeg, authentication, multiple concurrent users.
