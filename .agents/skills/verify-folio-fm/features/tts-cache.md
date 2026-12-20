# TTS cache

Every synthesized audio chunk is cached on disk by the sha256 of voice, model version, and chunk text, so identical text is never synthesized twice, across jobs and across restarts.

## Sub-features

- `cache-store` each new chunk text produces one `data/tts_cache/<sha256>.wav`.
- `cache-hit` a repeated chunk text reuses the existing wav; its file modification time does not change.
- `resume` chunk rows are written with `INSERT OR REPLACE`, so a crash mid TTS resumes without a constraint failure and finishes the manifest.

## How to get to it (user POV)

- Upload the same PDF twice, or restart the app mid job. The second run finishes faster and `data/tts_cache/` does not grow for unchanged text.

## Driving it with curl

Preconditions:

- The app is healthy per SKILL.md Doctor.
- Ollama and Kokoro prerequisites from audiobook-pipeline.md hold.
- One completed job exists, from audiobook-pipeline.md.

- **Record cache state.** Run `stat -f '%m %N' data/tts_cache/*.wav > /tmp/before.txt` and `cat data/jobs/<id>/chunks.json`.
- **Re-upload the same PDF.** Upload the same file again, poll `GET /jobs/<id2>` to done, then `stat -f '%m %N' data/tts_cache/*.wav > /tmp/after.txt`.
- **Compare.** Parse both chunks.json files. For every hash present in both, the wav modification time must be unchanged. New wavs may appear only for hashes that exist solely in the second job.
- **Resume check.** The chunks table must show one row per chunk for the second job with status `done`, written without error.

## Gotchas

- The cache key includes the cleaned text, and the Ollama cleaner is stochastic. Two uploads of the same PDF may share only some hashes. Assert on the shared subset, never on full equality.
- For a deterministic full cache hit, reuse identical cleaned text, for example by copying `data/jobs/<id>/cleaned/` into a new job before its TTS stage.
- macOS `stat` uses `-f '%m %N'`, not GNU `-c`.
