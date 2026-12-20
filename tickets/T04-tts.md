# T04: Kokoro TTS with hash cache

- Status: todo
- Estimate: 1 hour (hour 4 of 6)
- Depends on: T03
- Touches: `tts.py`, `pipeline.py`, `db.py` (chunks table)

## Goal

Synthesize every chunk of cleaned text with Kokoro 82M, caching audio on disk by text hash so restarts and repeated books are free.

## Tasks

- Add `tts.py`. Split each cleaned chapter into sentence groups of at most roughly 600 characters, breaking at sentence ends.
- For each chunk compute `sha256(chunk text + voice + model version)` and look for `data/tts_cache/<hash>.wav`. Synthesize with Kokoro only on a cache miss.
- Insert one row per chunk into the `chunks` table with index, hash, status pending, and audio path. Mark done after the wav exists.
- Write a per-chapter chunk manifest under `data/jobs/<id>/` so `stitch.py` can find the audio in order.
- Wire the stage into `pipeline.py` with status speaking, and update the job progress fields as chunks complete.

## Acceptance criteria

- [ ] Every chapter produces wav files in `data/tts_cache` and a chunk manifest in the job folder.
- [ ] Each wav has a duration greater than zero according to ffprobe.
- [ ] Re-running a job does not re-synthesize cached chunks. Check that wav file modification times are unchanged.
- [ ] The `chunks` table shows all chunks done and the job progress shows chunks done equals chunks total.
- [ ] A cache hit is used even across different jobs, since the cache key is the text hash.

## Verification

Run a short book end to end. Delete nothing, run the same book again, and confirm via file modification times that no wav was re-synthesized.

## Out of scope

Voice selection UI (one fixed default voice), GPU support, streaming playback, MP3 output.
