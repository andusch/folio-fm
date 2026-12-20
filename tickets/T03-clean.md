# T03: Ollama clean pass

- Status: todo
- Estimate: 1 hour (hour 3 of 6)
- Depends on: T02
- Touches: `clean.py`, `pipeline.py`

## Goal

Send each chapter through Ollama once and save narration-ready text under `data/jobs/<id>/cleaned/`.

## Tasks

- Add `clean.py`. For each chapter file, make one call to the local Ollama API with model `qwen3:8b`.
- The prompt asks for text rewritten for listening: expand symbols and abbreviations, spell out numbers, remove page furniture, keep meaning. One system prompt, kept short.
- Disable thinking so no reasoning tokens are produced, and set `keep_alive` to 0 so the model unloads from memory before TTS starts.
- Write the cleaned text to `data/jobs/<id>/cleaned/NN.txt`. Skip the call if the cleaned file already exists, so restarts do not pay for the pass twice.
- Wire the stage into `pipeline.py` with status cleaning.

## Acceptance criteria

- [ ] Every chapter has a cleaned file after the stage runs.
- [ ] The cleaned output contains no reasoning text and no markup the TTS would read aloud.
- [ ] `ollama ps` shows no loaded model after the pass finishes.
- [ ] If Ollama is not running, the job status is error and the error text says Ollama is unreachable.
- [ ] Re-running a job whose cleaned files exist skips the Ollama calls.

## Verification

Run one job through the cleaning stage. Compare `chapters/01.txt` with `cleaned/01.txt`. Run `ollama ps` afterwards and confirm the model is unloaded.

## Out of scope

Prompt tuning beyond one solid default, batching multiple chapters into one call, retry logic beyond one retry per chapter.
