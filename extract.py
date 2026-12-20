import json
import os
import re

import pypdf

import db

HEADING_PREFIX = re.compile(r"(?i)^(chapter|part|section)\b")


def _flatten_outline(outline):
    items = []
    for item in outline:
        if isinstance(item, list):
            items.extend(_flatten_outline(item))
        else:
            items.append(item)
    return items


def chapters_from_spans(spans, total_pages):
    chapters = []
    for i, (title, start) in enumerate(spans):
        end = spans[i + 1][1] - 1 if i + 1 < len(spans) else total_pages
        chapters.append({"n": i + 1, "title": title, "start_page": start, "end_page": end})
    return chapters


def _is_heading(line):
    line = line.strip()
    if not line or len(line) >= 80 or line.endswith("."):
        return False
    if HEADING_PREFIX.match(line):
        return True
    letters = [c for c in line if c.isalpha()]
    return bool(letters) and sum(c.isupper() for c in letters) / len(letters) >= 0.7


def heading_chapters(page_texts):
    spans = []
    for i, text in enumerate(page_texts):
        for line in text.splitlines():
            if _is_heading(line):
                spans.append((line.strip(), i + 1))
                break
    if not spans:
        return [{"n": 1, "title": "Full text", "start_page": 1, "end_page": len(page_texts)}]
    return chapters_from_spans(spans, len(page_texts))


def run(job_id):
    job_dir = os.path.join(db.DATA_DIR, "jobs", job_id)
    index_path = os.path.join(job_dir, "chapters.json")
    if os.path.exists(index_path):
        return
    reader = pypdf.PdfReader(os.path.join(db.DATA_DIR, "uploads", job_id + ".pdf"))
    if len(reader.pages) > 1000:
        raise ValueError("PDF has %d pages; the limit is 1000" % len(reader.pages))
    page_texts = [page.extract_text() or "" for page in reader.pages]
    if not "".join(page_texts).strip():
        raise ValueError(
            "PDF has no extractable text; scanned pages need OCR which is not supported"
        )
    outline = _flatten_outline(reader.outline) if reader.outline else []
    if outline:
        spans = [
            (str(dest.title), reader.get_destination_page_number(dest) + 1)
            for dest in outline
        ]
        chapters = chapters_from_spans(spans, len(reader.pages))
    else:
        chapters = heading_chapters(page_texts)
    chapters_dir = os.path.join(job_dir, "chapters")
    os.makedirs(chapters_dir, exist_ok=True)
    for ch in chapters:
        text = "\n".join(page_texts[ch["start_page"] - 1 : ch["end_page"]])
        with open(
            os.path.join(chapters_dir, "%02d.txt" % ch["n"]), "w", encoding="utf-8"
        ) as f:
            f.write(text)
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(chapters, f, indent=2)
    db.set_chapters(job_id, len(chapters))
