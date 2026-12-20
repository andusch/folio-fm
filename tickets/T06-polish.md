# T06: resume, progress, errors, README

- Status: todo
- Estimate: 1 hour (hour 6 of 6)
- Depends on: T05
- Touches: `worker.py`, `pipeline.py`, `app.py`, `README.md`

## Goal

Make restarts resume cleanly, make progress visible while a job runs, and leave a README a new person can follow.

## Tasks

- Confirm the resume rule end to end: on startup the worker re-claims every job that is not done or error, and the pipeline re-enters at the first incomplete stage. The TTS cache already skips synthesized chunks.
- Add route GET /jobs/<id>/status.json returning status, stage, chunks done, chunks total, and error. The job page polls it while the job is not done.
- Surface failures: any stage exception sets status error and stores the exception message on the job row, shown on the job page.
- Write `README.md`: what Folio FM does, the one command to run, the pipeline stages, where data lives, how the TTS cache works, and the ticket list.

## Acceptance criteria

- [ ] Kill the server during the speaking stage, restart it, and confirm the job resumes without re-synthesizing cached chunks. Wav modification times stay unchanged.
- [ ] The status endpoint returns live counts while a job runs.
- [ ] A forced failure, for example Ollama stopped, leaves the job in error with a readable message on the job page.
- [ ] The README lets someone clone, install requirements, and produce an audiobook in under ten minutes.

## Verification

Start a job, kill the process mid stage, restart, and watch the job finish. Then read the README as if you were new and follow it once.

## Out of scope

Authentication, multiple users, deleting jobs, re-uploading over an existing job, deployment.
