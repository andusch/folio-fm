## What and why

One or two sentences. State what changes for the user and why.

## Verification

- [ ] `python3 -c "import app, db, worker, pipeline, extract, clean"` exits 0
- [ ] `bash .agents/skills/verify-folio-fm/helpers/drive.sh <run-id>` passes and the job reaches `done` (evidence kept local, not committed)
- [ ] Manual check, described here:

## Contract checks

- [ ] The clean pass still uses `qwen3:8b` with `think: false` and `keep_alive: 0`, or an approved issue covers the change
- [ ] No new dependency outside `requirements.txt`, or the addition is explained above
- [ ] The diff has no files from `data/`, no PDFs, no m4b or wav files, no logs, no evidence directories, and no absolute paths from a local machine

## Docs

- [ ] README or CONTRIBUTING updated if setup or behavior changed
