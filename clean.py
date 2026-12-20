import json
import logging
import os
import socket
import time
import urllib.error
import urllib.request

import db

log = logging.getLogger("folio.clean")

MODEL = "qwen3:8b"
ALLOWED_MODELS = ("qwen3:8b",)
MAX_RETRIES = 2
RETRY_BACKOFF = 5


def _timeout():
    return int(os.environ.get("OLLAMA_TIMEOUT", "180"))

SYSTEM = (
    "Rewrite the text so it sounds natural when read aloud: expand "
    "abbreviations and symbols into words, spell out numbers and dates, "
    "remove page furniture such as running headers, footers and page "
    "numbers, keep the meaning and paragraph structure. Return only the "
    "rewritten narration text. No introduction, no commentary, no markdown, "
    "no bullet points, no bold text, no quotation marks around the output."
)


def _base_url():
    return os.environ.get("OLLAMA_URL", "http://localhost:11434")


def _model():
    model = os.environ.get("OLLAMA_MODEL", MODEL)
    if model not in ALLOWED_MODELS:
        raise RuntimeError(
            "Model %r is not in the allowlist (%s). Pass 1 is locked to %s."
            % (model, ", ".join(ALLOWED_MODELS), MODEL)
        )
    return model


def _generate(base_url, model, text):
    url = base_url + "/api/generate"
    body = json.dumps(
        {
            "model": model,
            "system": SYSTEM,
            "prompt": text,
            "stream": False,
            "think": False,
            "keep_alive": 0,
        }
    ).encode("utf-8")
    last_error = None
    for attempt in range(1, MAX_RETRIES + 2):
        req = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"}
        )
        start = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=_timeout()) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            if not isinstance(payload, dict) or "response" not in payload:
                raise ValueError(
                    "missing 'response' field in reply: %s" % str(payload)[:200]
                )
            return payload["response"]
        except urllib.error.HTTPError as exc:
            elapsed = time.monotonic() - start
            detail = exc.read().decode("utf-8", "replace")[:300]
            log.warning(
                "ollama http error: class=%s url=%s model=%s status=%s elapsed=%.1fs body=%s",
                type(exc).__name__, url, model, exc.code, elapsed, detail,
            )
            last_error = RuntimeError(
                "Ollama returned HTTP %d for model %s at %s after %.1fs: %s"
                % (exc.code, model, url, elapsed, detail)
            )
            if 400 <= exc.code < 500:
                raise last_error
        except (urllib.error.URLError, ConnectionError, socket.timeout, TimeoutError) as exc:
            elapsed = time.monotonic() - start
            reason = getattr(exc, "reason", exc)
            if isinstance(reason, (socket.timeout, TimeoutError)):
                log.warning(
                    "ollama timeout: class=%s url=%s model=%s elapsed=%.1fs",
                    type(exc).__name__, url, model, elapsed,
                )
                last_error = RuntimeError(
                    "Ollama timed out after %.1fs at %s (model %s)"
                    % (elapsed, url, model)
                )
            else:
                log.warning(
                    "ollama unreachable: class=%s url=%s model=%s elapsed=%.1fs reason=%s",
                    type(exc).__name__, url, model, elapsed, reason,
                )
                last_error = RuntimeError(
                    "Ollama is unreachable at %s (%s: %s)"
                    % (base_url, type(exc).__name__, reason)
                )
        except (ValueError, json.JSONDecodeError) as exc:
            elapsed = time.monotonic() - start
            log.warning(
                "ollama bad reply: class=%s url=%s model=%s elapsed=%.1fs error=%s",
                type(exc).__name__, url, model, elapsed, exc,
            )
            raise RuntimeError(
                "Ollama returned an invalid reply for model %s at %s after %.1fs: %s"
                % (model, url, elapsed, exc)
            )
        if attempt <= MAX_RETRIES:
            time.sleep(RETRY_BACKOFF * attempt)
    raise last_error


def run(job_id):
    base_url = _base_url()
    model = _model()
    job_dir = os.path.join(db.DATA_DIR, "jobs", job_id)
    with open(os.path.join(job_dir, "chapters.json"), encoding="utf-8") as f:
        chapters = json.load(f)
    cleaned_dir = os.path.join(job_dir, "cleaned")
    os.makedirs(cleaned_dir, exist_ok=True)
    for ch in chapters:
        out_path = os.path.join(cleaned_dir, "%02d.txt" % ch["n"])
        if os.path.exists(out_path):
            continue
        with open(
            os.path.join(job_dir, "chapters", "%02d.txt" % ch["n"]), encoding="utf-8"
        ) as f:
            text = f.read()
        start = time.monotonic()
        cleaned = _generate(base_url, model, text)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(cleaned)
        log.info(
            "cleaned chapter %d/%d job=%s model=%s chars=%d elapsed=%.1fs",
            ch["n"], len(chapters), job_id, model, len(cleaned),
            time.monotonic() - start,
        )
