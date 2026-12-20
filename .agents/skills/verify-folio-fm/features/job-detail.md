# Job detail

The job page shows one job's filename, status, chunk progress, and error text, and links back to the list.

## Sub-features

- `detail-shows-status` renders `Status:`, `Progress:`, and `Error:` lines.
- `detail-404` returns 404 for an unknown job id.
- `detail-terminal-states` polling reaches `done` or `error` and stops.

## How to get to it (user POV)

- Press a job link on the home page, or open `http://127.0.0.1:8765/jobs/<id>` directly after an upload redirect.

## Driving it with curl

Preconditions:

- The app is healthy per SKILL.md Doctor.
- One job exists, from upload-pdf.md.

- **Show job.** Run `curl -s http://127.0.0.1:8765/jobs/<id>`. Expect `Status: <status>`, `Progress: 0/0`, and `Error:` lines plus the filename heading.
- **Unknown job.** Run `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8765/jobs/nope`. Expect `404`.
- **Poll to terminal state.** Run `curl -s http://127.0.0.1:8765/jobs/<id>` in a loop with a short sleep until `Status: done` or `Status: error` appears. Capture each poll's body as evidence.

## Gotchas

- A scanned PDF with no text fails at extraction. The error line then reads that the PDF has no extractable text.
- If Ollama is down, the job reaches `error` in the cleaning stage with an Ollama unreachable message. That is a correct error path, not a verification failure.
