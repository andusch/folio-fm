# T05: ffmpeg stitch to m4b plus download

- Status: todo
- Estimate: 1 hour (hour 5 of 6)
- Depends on: T04
- Touches: `stitch.py`, `app.py`

## Goal

Stitch all chapter audio into one m4b with chapter markers, and let the user download it from the job page.

## Tasks

- Add `stitch.py`. For each chapter, build an ffmpeg concat list from its chunk manifest in order.
- Concat all chapters into one stream, run loudness normalization, and encode to AAC in an m4b container.
- Write an ffmetadata file with one chapter entry per chapter, using the title and page range from `chapters.json`, and mux it in so players show chapter markers.
- Save the result as `data/jobs/<id>/book.m4b` and store the path on the job row.
- Add route GET /jobs/<id>/download in `app.py` that serves the m4b with the right content type and a download filename based on the original PDF name.
- Wire the stage into `pipeline.py` with status stitching, then done.

## Acceptance criteria

- [ ] `book.m4b` exists for a finished job.
- [ ] `ffprobe` shows a duration greater than zero and the same number of chapters as `chapters.json`.
- [ ] The download route returns the file with an m4b content type and a sensible filename.
- [ ] The file plays in a standard player and chapter markers are visible.
- [ ] The job list shows done and links to the download.

## Verification

Finish one short job, run ffprobe on `book.m4b`, check the chapter count, and download the file from the job page.

## Out of scope

Cover art, MP3 output, bitrate tuning beyond a sane default, uploading the result anywhere.
