# Download the audiobook

A finished job serves its m4b at `/jobs/<id>/download` as an attachment named after the original PDF, with the `.pdf` extension replaced by `.m4b`.

## Sub-features

- `download-done` returns 200 with `Content-Disposition: attachment` and the m4b bytes for a done job.
- `download-404` returns 404 for an unknown id, a job that is not done, or a missing file.
- `download-bytes` the served body is byte-identical to `data/jobs/<id>/book.m4b`.

## How to get to it (user POV)

- Open `http://127.0.0.1:8765/jobs/<id>/download` for a finished job, for example after following an upload redirect and waiting for `Status: done`.

## Driving it with curl

Preconditions:

- The app is healthy per SKILL.md Doctor.
- One job has reached `Status: done`, from audiobook-pipeline.md.

- **Download.** Run `curl -s -D - -o /tmp/book.m4b http://127.0.0.1:8765/jobs/<id>/download`. Expect `HTTP/1.1 200 OK`, a `Content-Disposition: attachment; filename=<name>.m4b` header, and a `Content-Length` equal to the m4b file size.
- **Confirm bytes.** Run `cmp /tmp/book.m4b data/jobs/<id>/book.m4b`. Expect no output, meaning identical.
- **Confirm rejection.** Run `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8765/jobs/nope/download`. Expect `404`.

## Gotchas

- The route checks status, `output_path`, and file existence, so a job still running returns 404, not a partial file.
- The download name derives from the uploaded filename. A PDF named `report.pdf` downloads as `report.m4b`.
