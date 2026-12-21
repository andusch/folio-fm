import hashlib
import json
import os
import re

import numpy as np
import soundfile as sf

import db

VOICE = "af_heart"
MODEL_VERSION = "kokoro-0.7.8"
SAMPLE_RATE = 24000

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def split_chunks(text, max_len=600):
    chunks = []
    current = ""
    for sentence in _SENTENCE_END.split(text.strip()):
        if not sentence:
            continue
        if len(sentence) > max_len:
            if current:
                chunks.append(current)
                current = ""
            start = 0
            while start < len(sentence):
                end = min(start + max_len, len(sentence))
                if end < len(sentence):
                    space = sentence.rfind(" ", start, end)
                    if space > start:
                        chunks.append(sentence[start:space])
                        start = space + 1
                        continue
                chunks.append(sentence[start:end])
                start = end
            continue
        if current and len(current) + 1 + len(sentence) > max_len:
            chunks.append(current)
            current = sentence
        else:
            current = current + " " + sentence if current else sentence
    if current:
        chunks.append(current)
    return chunks


def _hash(text):
    return hashlib.sha256((VOICE + MODEL_VERSION + text).encode("utf-8")).hexdigest()


def _to_array(audio):
    if hasattr(audio, "detach"):
        return audio.detach().cpu().numpy()
    return np.asarray(audio)


def _synthesize(pipeline, text, audio_path):
    segments = [audio for _, _, audio in pipeline(text, voice=VOICE, speed=1)]
    audio = np.concatenate([_to_array(s) for s in segments])
    tmp_path = audio_path + ".tmp"
    sf.write(tmp_path, audio, SAMPLE_RATE, format="WAV")
    os.replace(tmp_path, audio_path)


def run(job_id):
    # Import kokoro lazily so that importing this module (e.g. in CI or for
    # split_chunks/_hash tests) does not require the heavy kokoro/torch
    # dependency chain to be installed.
    from kokoro import KPipeline

    job_dir = os.path.join(db.DATA_DIR, "jobs", job_id)
    manifest_path = os.path.join(job_dir, "chunks.json")
    if os.path.exists(manifest_path):
        return
    pipeline = KPipeline(lang_code="a")
    with open(os.path.join(job_dir, "chapters.json"), encoding="utf-8") as f:
        chapters = json.load(f)
    chunk_list = []
    for ch in chapters:
        path = os.path.join(job_dir, "cleaned", "%02d.txt" % ch["n"])
        with open(path, encoding="utf-8") as f:
            for piece in split_chunks(f.read()):
                chunk_list.append((ch["n"], piece))
    total = len(chunk_list)
    db.set_progress(job_id, 0, total)
    cache_dir = os.path.join(db.DATA_DIR, "tts_cache")
    os.makedirs(cache_dir, exist_ok=True)
    manifest = []
    for idx, (chapter, text) in enumerate(chunk_list):
        text_hash = _hash(text)
        audio_path = os.path.join(cache_dir, text_hash + ".wav")
        if not os.path.exists(audio_path):
            _synthesize(pipeline, text, audio_path)
        db.add_chunk(job_id, idx, text_hash, audio_path)
        manifest.append(
            {
                "idx": idx,
                "chapter": chapter,
                "text_hash": text_hash,
                "audio_path": audio_path,
            }
        )
        db.set_progress(job_id, idx + 1, total)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
