import json
import os
import shutil
import subprocess

import soundfile

import db


def _ffmpeg():
    return (
        os.environ.get("FFMPEG")
        or shutil.which("ffmpeg")
        or "/opt/homebrew/bin/ffmpeg"
    )


def _escape(value):
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace("=", "\\=")
        .replace(";", "\\;")
        .replace("#", "\\#")
        .replace("\r", "")
        .replace("\n", "\\n")
    )


def run(job_id):
    job_dir = os.path.join(db.DATA_DIR, "jobs", job_id)
    out_path = os.path.join(job_dir, "book.m4b")
    if os.path.exists(out_path):
        db.set_output(job_id, out_path)
        return
    with open(os.path.join(job_dir, "chapters.json"), encoding="utf-8") as f:
        chapters = json.load(f)
    with open(os.path.join(job_dir, "chunks.json"), encoding="utf-8") as f:
        chunks = sorted(json.load(f), key=lambda c: c["idx"])
    chapter_ms = {ch["n"]: 0 for ch in chapters}
    for chunk in chunks:
        duration_ms = int(round(soundfile.info(chunk["audio_path"]).duration * 1000))
        chapter_ms[chunk["chapter"]] += duration_ms
    ffmeta_path = os.path.join(job_dir, "chapters.ffmeta")
    with open(ffmeta_path, "w", encoding="utf-8") as f:
        f.write(";FFMETADATA1\n")
        start = 0
        for ch in chapters:
            end = start + chapter_ms[ch["n"]]
            f.write("[CHAPTER]\n")
            f.write("TIMEBASE=1/1000\n")
            f.write("START=%d\n" % start)
            f.write("END=%d\n" % end)
            f.write("title=%s\n" % _escape(ch["title"]))
            start = end
    concat_path = os.path.join(job_dir, "concat.txt")
    with open(concat_path, "w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write("file '%s'\n" % os.path.abspath(chunk["audio_path"]))
    cmd = [
        _ffmpeg(),
        "-y",
        "-f", "concat", "-safe", "0", "-i", concat_path,
        "-i", ffmeta_path,
        "-map", "0:a",
        "-map_metadata", "1",
        "-af", "loudnorm",
        "-c:a", "aac", "-b:a", "128k",
        "-f", "mp4", out_path,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join(proc.stderr.strip().splitlines()[-10:])
        raise RuntimeError("ffmpeg exited %d: %s" % (proc.returncode, tail))
    db.set_output(job_id, out_path)
