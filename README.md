# Folio FM

Folio FM is a minimal local web app that turns a PDF into an audiobook (m4b): you upload a PDF, it splits the text into chapters, cleans the text for reading aloud with a local Ollama model, synthesizes speech with Kokoro TTS, and stitches the audio into a single m4b file with chapter markers that you download from the job page.

## Legal

Use Folio FM only with files you have the legal right to convert and listen to, for example books you own, public-domain works, or texts whose authors allow this use. You are responsible for every file you upload. The app runs locally on your machine; your files go to your local Ollama and Kokoro TTS processes and nowhere else.

## Platform support

| Platform | Setup script | Status |
|---|---|---|
| macOS (Apple Silicon) | `./setup.sh` | Tested, primary platform |
| macOS (Intel) | `./setup.sh` | Supported (Homebrew at `/usr/local`) |
| Linux (Ubuntu/Debian) | `./setup.sh` | Supported (apt) |
| Linux (Fedora/RHEL) | `./setup.sh` | Supported (dnf) |
| Linux (Arch) | `./setup.sh` | Supported (pacman) |
| Windows 10/11 | `setup.ps1` | Supported (PowerShell) |

CI runs on `ubuntu-latest`, `macos-latest`, and `windows-latest` with Python 3.12.

## Requirements

- conda (Miniconda or Anaconda), on `PATH` or in a standard install location. `setup.sh` / `setup.ps1` find it in the usual places
- Python **3.9 to 3.12** with the packages from `requirements.txt`. Python 3.13+ cannot install them: `kokoro==0.7.8` requires `misaki>=0.7.8`, and every `misaki>=0.7.5` declares `Requires-Python <3.13` (kokoro also pins `numpy==1.26.4`, which has no 3.13+ wheels). So if your default `python3` is conda base 3.14, `pip3 install -r requirements.txt` fails with `No matching distribution found for misaki>=0.7.8`. Use the setup script below, which creates a dedicated conda env on Python 3.12.
- `torch==2.8.0` is pinned in `requirements.txt` because kokoro 0.7.8 loads its model with `torch.jit.script`, which newer torch releases removed
- `fonttools` is in `requirements.txt` because pypdf imports it at runtime to decode CFF embedded font encodings. Without it, many real-world PDFs extract as garbled or empty text
- **espeak-ng** and **ffmpeg** (Kokoro needs espeak-ng for phonemization, stitching needs ffmpeg) — install per-OS below
- Ollama running locally with the model pulled: `ollama pull qwen3:8b`

### Installing espeak-ng and ffmpeg

**macOS** (Homebrew):
```
brew install espeak-ng ffmpeg
```
- Apple Silicon: Homebrew installs to `/opt/homebrew/bin/`
- Intel: Homebrew installs to `/usr/local/bin/`

**Linux** (Debian/Ubuntu):
```
sudo apt install espeak-ng ffmpeg
```

**Linux** (Fedora/RHEL):
```
sudo dnf install espeak-ng ffmpeg
```

**Linux** (Arch):
```
sudo pacman -S espeak-ng ffmpeg
```

**Windows** (winget):
```
winget install espeak-ng ffmpeg
```

**Windows** (Chocolatey):
```
choco install espeak-ng ffmpeg
```

**Windows** (manual): Download ffmpeg from https://ffmpeg.org/download.html and espeak-ng from https://github.com/espeak-ng/espeak-ng/releases, then add both to your `PATH`. Kokoro needs the espeak-ng library discoverable — ensure `espeak-ng.dll` (or the `lib` directory) is on `PATH` or set `PHONEMIZER_ESPEAK_LIBRARY` to the full path of the DLL.

### Installing Ollama

**macOS / Linux**:
```
curl -fsSL https://ollama.com/install.sh | sh
```

**Windows**: Download from https://ollama.com/download/windows

Then pull the model on any OS:
```
ollama pull qwen3:8b
```

## Run

### macOS / Linux

One-time setup: it creates the `folio-fm` conda env (Python 3.12) and installs `requirements.txt` into it with that env's pip. Safe to re-run:

```
./setup.sh
```

Then start the app:

```
conda activate folio-fm
python3 app.py
```

### Windows

One-time setup (PowerShell):

```
powershell -ExecutionPolicy Bypass -File setup.ps1
```

Then start the app:

```
conda activate folio-fm
python app.py
```

### All platforms

Then open http://127.0.0.1:8765, upload a PDF, and watch the job page. The page polls `/jobs/<id>/status.json` every 2 seconds while the job runs and reloads itself when the job finishes, showing a Download m4b link.

If your default `python3` is already Python 3.9 to 3.12 (for example `/usr/bin/python3` on macOS), skip conda and run `pip3 install -r requirements.txt`, then `python3 app.py`.

## How the pipeline works

1. Upload: the PDF is saved to `data/uploads/<id>.pdf` and a job row is created.
2. Extract (`extract.py`): PDF text is split into chapters using the PDF outline, or heading lines when there is no outline. Chapters are written to `data/jobs/<id>/chapters/`.
3. Clean (`clean.py`): each chapter is sent to Ollama (`qwen3:8b`, `keep_alive: 0` so the model unloads after each call) to rewrite the text for natural speech. Output goes to `data/jobs/<id>/cleaned/`.
4. Speak (`tts.py`): cleaned text is split into chunks and synthesized with Kokoro TTS. Each chunk's audio is cached in `data/tts_cache/<sha256>.wav`, keyed by the hash of voice + model + text, so a chunk is never synthesized twice. Progress is stored on the job row as `chunks_done`/`chunks_total`.
5. Stitch (`stitch.py`): ffmpeg concatenates the chunk wavs into `data/jobs/<id>/book.m4b` with chapter markers from an FFMETADATA file.
6. Download: `GET /jobs/<id>/download` serves the m4b as an attachment.

Machine-readable status is available at `GET /jobs/<id>/status.json` (id, filename, status, chapters_total, chunks_done, chunks_total, error, has_output).

## Security notes

The app binds to `127.0.0.1:8765` and answers only to its own host names, so DNS rebinding gets a 403. State-changing routes reject cross-site requests via `Sec-Fetch-Site` and `Origin` checks. Uploads are capped at 50 MB and must start with the `%PDF-` magic. Responses carry `X-Content-Type-Options`, `X-Frame-Options`, and a restrictive CSP. Runtime data under `data/` is created with owner-only permissions (0700/0600) on macOS and Linux. **On Windows, `chmod 0o600` is not enforced** — Windows uses ACLs instead of POSIX mode bits, and `os.chmod` only toggles the read-only flag. Access control on Windows relies on the user's profile directory permissions. Set the `FOLIO_TOKEN` environment variable to require a shared secret on every request; the pages then send it automatically, and other callers must pass it as an `X-Folio-Token` header or a `token` form field. All dependencies in `requirements.txt` are pinned.

## Where data lives

All runtime data is under `data/` (gitignored):

- `data/uploads/` holds uploaded PDFs
- `data/jobs/<id>/` holds per-job chapters, cleaned text, the chunk manifest, and `book.m4b`
- `data/tts_cache/` holds synthesized chunk audio, one wav per sha256
- `data/jobs.db` is the SQLite database with job and chunk rows

## Resume behavior

Restarting the app is safe: on startup the worker requeues every job that is not `done` or `error`, and each pipeline stage skips artifacts that already exist on disk (chapters, cleaned text, chunk manifest, `book.m4b`). The TTS cache is hash-keyed, so cached audio is never re-synthesized after a restart.

## Tickets

The build is tracked in hourly tickets under `tickets/` (see `tickets/README.md`): T01 skeleton, T02 extract, T03 clean, T04 TTS, T05 stitch, T06 polish.

## Verification

Scripted end-to-end verification lives in `.agents/skills/verify-folio-fm`. Drive the real HTTP routes with curl to prove upload, job tracking, and pipeline behavior after changing the app. Run `bash .agents/skills/verify-folio-fm/helpers/drive.sh <run-id>` from the repo root. Evidence lands in `.agents/skills/verify-folio-fm/evidence/<run-id>/`, which is gitignored: keep it local and never commit it.

## License

MIT. See [LICENSE](LICENSE).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the pinned stack (Python 3.9 to 3.12, `qwen3:8b` with `think: false`, fontTools, `torch==2.8.0`) and the verification steps every change needs. Pull requests and issues use the templates in `.github/`.
