---
name: verify-folio-fm
description: Drive the Folio FM local web app (Flask on 127.0.0.1:8765) over plain HTTP to prove upload, job tracking, and pipeline behavior. Use after changing app.py, db.py, worker.py, pipeline.py, extract.py, or clean.py, and before claiming any ticket done.
---

# Verify Folio FM

Folio FM is a single-process local web app. The user surface is a browser page at `http://127.0.0.1:8765` with an upload form and job pages, backed by the same routes over plain HTTP. There is no auth. Verification drives the real HTTP routes with curl, never internal functions.

Project root: `/Users/andu/Documents/Coding/Projects/folio-fm`. All paths below are relative to it.

## Launch

- Install deps once: `pip3 install -r requirements.txt`.
- Start the app in the background and record the PID: `python3 app.py > /tmp/folio-verify-server.log 2>&1 & echo $! > /tmp/folio-verify.pid`.
- Ready means usable, not just answering. The log shows `Running on http://127.0.0.1:8765` and `curl -s http://127.0.0.1:8765/` returns 200 with `Folio FM` in the body. The app creates `data/` and runs the schema migration on first start, so launch works from an empty data dir.
- Teardown: `kill $(cat /tmp/folio-verify.pid)`. Never kill by process name.

## Doctor

Run this first whenever anything looks off. All checks are read-only.

- `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8765/` prints `200`.
- `curl -s http://127.0.0.1:8765/ | grep -q "Folio FM"` succeeds. If the port answers but the body differs, another process owns port 8765. Stop and report; do not drive a foreign instance.
- From the project root, `python3 -c "import app, db, worker, pipeline, extract, clean"` exits 0.

## Drive

Harness: plain HTTP with curl. Routes and stable handles:

- `GET /` renders the upload form and the job list. File input name is `pdf`, submit button text is `Upload`.
- `POST /upload` with multipart field `pdf`. Returns 400 when the field is missing, 302 with a `Location: /jobs/<id>` header on success.
- `GET /jobs/<id>` renders the job page. Stable strings in the body: `Status:`, `Progress:`, `Error:`. Returns 404 for an unknown id.
- Poll `GET /jobs/<id>` until the status is `done` or `error`. During `speaking`, `Progress: n/n` climbs as chunks synthesize.
- `GET /jobs/<id>/download` serves the finished m4b as an attachment named after the PDF, or 404. Compare the body with `cmp` against `data/jobs/<id>/book.m4b`.
- Side-effect locations to observe: `data/uploads/<id>.pdf`, `data/jobs/<id>/chapters/`, `cleaned/`, `chunks.json`, and `data/tts_cache/<sha256>.wav`.

Sample PDF for uploads: `python3 .agents/skills/verify-folio-fm/helpers/make_sample_pdf.py /tmp/verify-sample.pdf`.

One-shot helper: `bash .agents/skills/verify-folio-fm/helpers/drive.sh RUN_ID` launches the app, runs doctor, drives the upload feature end to end, captures evidence, and tears down. It prints the evidence directory.

## Evidence

Evidence goes to `.agents/skills/verify-folio-fm/evidence/<RUN_ID>/`: server log, doctor output, upload response headers, each job-page poll, the final job page, the jobs.db row, and listings of `data/uploads` and `data/jobs/<id>`.

Proof standard: exercise the real user path over HTTP, capture the action and the resulting state, and verify side effects (the PDF on disk in `data/uploads`, the row in `data/jobs.db`, chapter files in `data/jobs/<id>/`) next to what the page shows. A 200 status alone is not proof. Record the feature id and route used with every artifact.

## Cleanup

- Kill only the PID the run started.
- Remove the run's scratch sample PDF from /tmp.
- Leave `data/` alone. Jobs created during verification are normal runtime state; the evidence directory holds the proof and must survive teardown.
- If `data/` did not exist before the run and the project needs a clean tree, deleting the whole `data/` directory is safe only because the app recreates it. Prefer leaving it; it is gitignored.

## Helpers

- `helpers/make_sample_pdf.py` writes a small valid two-chapter PDF using pypdf. Invocation: `python3 helpers/make_sample_pdf.py OUT.pdf`.
- `helpers/drive.sh` runs one full verification pass. Invocation: `bash helpers/drive.sh RUN_ID` from the project root. Exits non-zero if doctor fails.

## Isolation limits

Only one instance can run at a time: the port (8765) and the data directory are fixed. Do not start a second instance while one is up; refusing to double-drive the shared instance is the correct behavior.
