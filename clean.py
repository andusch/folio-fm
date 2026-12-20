import json
import os
import urllib.error
import urllib.request

import db

MODEL = "qwen3:8b"
TIMEOUT = 900

SYSTEM = (
    "Rewrite the text so it sounds natural when read aloud: expand abbreviations "
    "and symbols into words, spell out numbers and dates, remove page furniture "
    "such as running headers, footers and page numbers, keep the meaning and "
    "paragraph structure. Output plain text only, nothing else."
)


def _base_url():
    return os.environ.get("OLLAMA_URL", "http://localhost:11434")


def _generate(base_url, text):
    body = json.dumps(
        {
            "model": MODEL,
            "system": SYSTEM,
            "prompt": text,
            "stream": False,
            "think": False,
            "keep_alive": 0,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        base_url + "/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))["response"]
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            "Ollama returned status %s: %s"
            % (exc.code, exc.read().decode("utf-8", "replace"))
        )
    except OSError:
        raise RuntimeError("Ollama is unreachable at %s" % base_url)


def run(job_id):
    base_url = _base_url()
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
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(_generate(base_url, text))
