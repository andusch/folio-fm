# Folio FM build tickets

Six hourly tickets, one per build hour. Work them in order. Each ticket follows the template below. Check a box only when you verified it by running the thing, not by reading the code.

## Ticket template

- Status: todo, in progress, done, blocked
- Estimate: hours and which build hour it belongs to
- Depends on: earlier ticket ids
- Touches: files the ticket creates or changes
- Goal: one or two sentences on what this ticket delivers
- Tasks: the concrete steps
- Acceptance criteria: checkboxes, all must pass before the ticket is done
- Verification: the command or click that proves it works
- Out of scope: what this ticket deliberately does not do

## Tickets

- [T01: skeleton, HTTP server, job database, worker stub](T01-skeleton.md), hour 1
- [T02: PDF extraction to chapters](T02-extract.md), hour 2
- [T03: Ollama clean pass](T03-clean.md), hour 3
- [T04: Kokoro TTS with hash cache](T04-tts.md), hour 4
- [T05: ffmpeg stitch to m4b plus download](T05-stitch.md), hour 5
- [T06: resume, progress, errors, README](T06-polish.md), hour 6
