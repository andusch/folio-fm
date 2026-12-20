# Job list

The home page lists every job, newest first, with its filename, status, and chunk progress, each linking to its job page.

## Sub-features

- `list-shows-jobs` renders one list item per job with filename and status.
- `list-links-detail` each item links to `/jobs/<id>`.
- `list-empty` an empty list renders with no items and no error.

## How to get to it (user POV)

- Open `http://127.0.0.1:8765/`.

## Driving it with curl

Preconditions:

- The app is healthy per SKILL.md Doctor.
- At least one upload has completed, from upload-pdf.md.

- **List jobs.** Run `curl -s http://127.0.0.1:8765/`. Expect the body to contain the uploaded filename, the literal `Status`-style rendering of the job as `<a href="/jobs/<id>">filename</a>`, and the `Folio FM` heading.
- **Confirm ordering.** Upload a second PDF and re-run the list. Expect the newer job's link to appear before the older one.

## Gotchas

- The list shows raw status strings (`queued`, `extracting`, `cleaning`, `speaking`, `stitching`, `done`, `error`). Match them literally.
- Progress renders as `done/total` chunks, `0/0` until the speaking stage, then climbs to `n/n` as chunks are synthesized.
