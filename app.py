import html
import json
import logging
import os
import sys
from urllib.parse import urlparse

# Local modules of this app; if one of these is missing it is a real bug,
# not a "wrong python" situation, so let it raise.
_LOCAL_MODULES = {"db", "worker", "pipeline", "extract", "clean", "stitch", "tts"}

try:
    from flask import Flask, redirect, request, send_file

    import db
    import worker
except ModuleNotFoundError as exc:
    if exc.name in _LOCAL_MODULES:
        raise
    sys.stderr.write(
        "\nFolio FM failed to start: Python module '%s' is not installed for\n"
        "the interpreter you ran (%s).\n"
        "\n"
        "Folio FM needs Python 3.9-3.12 with requirements.txt installed.\n"
        "Python 3.13+ cannot install them: kokoro==0.7.8 requires misaki>=0.7.8,\n"
        "and every misaki>=0.7.5 declares Requires-Python <3.13. If your default\n"
        "python3 is conda base (e.g. 3.14), run the setup script once:\n"
        "\n"
        "    macOS/Linux:   ./setup.sh\n"
        "    Windows:       powershell -ExecutionPolicy Bypass -File setup.ps1\n"
        "\n"
        "Then:\n"
        "\n"
        "    conda activate folio-fm\n"
        "    python3 app.py   (macOS/Linux)   or   python app.py   (Windows)\n"
        "\n"
        "Or, if your default python3 is already 3.9-3.12:\n"
        "\n"
        "    pip3 install -r requirements.txt\n"
        "    python3 app.py\n"
        % (exc.name or "unknown", sys.executable)
    )
    sys.exit(1)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "data", "uploads")

app = Flask(__name__)
# Reject request bodies larger than 50 MB with 413 instead of streaming
# them to disk.
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

ALLOWED_HOST_NAMES = {"127.0.0.1", "localhost", "::1"}
# Optional shared secret. When FOLIO_TOKEN is set, every request must carry
# it as an X-Folio-Token header or a token form field.
FOLIO_TOKEN = os.environ.get("FOLIO_TOKEN", "")


@app.before_request
def _guard():
    # The app must only answer to its own loopback origin. A rebound DNS
    # name or a foreign Host header gets 403 before any route runs.
    host_name = (request.host or "").split(":")[0].strip("[]")
    if host_name not in ALLOWED_HOST_NAMES:
        return "bad host", 403
    if FOLIO_TOKEN and request.headers.get("X-Folio-Token") != FOLIO_TOKEN \
            and request.form.get("token") != FOLIO_TOKEN:
        return "forbidden", 403
    if request.method not in ("GET", "HEAD"):
        # State-changing requests from another site are rejected. Browsers
        # send Sec-Fetch-Site and Origin on cross-site POSTs.
        sfs = request.headers.get("Sec-Fetch-Site")
        if sfs and sfs not in ("same-origin", "same-site", "none"):
            return "cross-site request rejected", 403
        origin = request.headers.get("Origin")
        if origin and (urlparse(origin).hostname or "") not in ALLOWED_HOST_NAMES:
            return "cross-origin request rejected", 403


@app.after_request
def _security_headers(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault(
        "Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'"
    )
    return resp


@app.route("/")
def index():
    items = "".join(
        '<li><a href="/jobs/{id}">{name}</a> &mdash; {status} ({done}/{total})</li>'.format(
            id=html.escape(j["id"]),
            name=html.escape(j["filename"]),
            status=html.escape(j["status"]),
            done=j["chunks_done"],
            total=j["chunks_total"],
        )
        for j in db.list_jobs()
    )
    token_field = (
        '<input type="hidden" name="token" value="%s">' % html.escape(FOLIO_TOKEN)
        if FOLIO_TOKEN
        else ""
    )
    return (
        "<h1>Folio FM</h1>"
        '<form method="post" action="/upload" enctype="multipart/form-data">'
        + token_field
        + '<input type="file" name="pdf">'
        '<button type="submit">Upload</button>'
        "</form>"
        "<h2>Jobs</h2>"
        "<ul>" + items + "</ul>"
    )


@app.route("/upload", methods=["POST"])
def upload():
    pdf = request.files.get("pdf")
    if pdf is None or not pdf.filename:
        return "missing or empty file field 'pdf'", 400
    if pdf.stream.read(5) != b"%PDF-":
        return "not a PDF file", 400
    pdf.stream.seek(0)
    job_id = db.create_job(pdf.filename)
    pdf.save(os.path.join(UPLOAD_DIR, job_id + ".pdf"))
    return redirect("/jobs/" + job_id)


@app.route("/jobs/<job_id>")
def job_detail(job_id):
    job = db.get_job(job_id)
    if job is None:
        return "not found", 404
    has_output = bool(
        job["status"] == "done"
        and job["output_path"]
        and os.path.exists(job["output_path"])
    )
    download_link = ""
    if has_output:
        download_link = '<p><a href="/jobs/{id}/download">Download m4b</a></p>'.format(
            id=html.escape(job["id"])
        )
    token_header = (
        "headers:{'X-Folio-Token':" + json.dumps(FOLIO_TOKEN) + "},"
        if FOLIO_TOKEN
        else ""
    )
    poll_script = (
        "<script>"
        "(function(){"
        "var url=" + json.dumps("/jobs/" + job["id"] + "/status.json") + ";"
        "var terminal=['done','error'];"
        "if(terminal.indexOf(" + json.dumps(job["status"]) + ")>=0){return;}"
        "function poll(){"
        "fetch(url," + token_header + ").then(function(r){return r.json();}).then(function(j){"
        "document.getElementById('status-line').textContent='Status: '+j.status;"
        "document.getElementById('progress-line').textContent="
        "'Progress: '+j.chunks_done+'/'+j.chunks_total;"
        "document.getElementById('error-line').textContent='Error: '+(j.error||'');"
        "if(terminal.indexOf(j.status)>=0){window.location.reload();return;}"
        "setTimeout(poll,2000);"
        "}).catch(function(){setTimeout(poll,2000);});"
        "}"
        "poll();"
        "})();"
        "</script>"
    )
    return (
        "<h1>" + html.escape(job["filename"]) + "</h1>"
        '<p id="status-line">Status: ' + html.escape(job["status"]) + "</p>"
        '<p id="progress-line">Progress: {}/{}</p>'.format(
            job["chunks_done"], job["chunks_total"]
        )
        + '<p id="error-line">Error: ' + html.escape(job["error"] or "") + "</p>"
        + download_link
        + '<p><a href="/">&larr; back</a></p>'
        + poll_script
    )


@app.route("/jobs/<job_id>/status.json")
def job_status(job_id):
    job = db.get_job(job_id)
    if job is None:
        return json.dumps({"error": "not found"}), 404, {"Content-Type": "application/json"}
    has_output = bool(
        job["status"] == "done"
        and job["output_path"]
        and os.path.exists(job["output_path"])
    )
    payload = {
        "id": job["id"],
        "filename": job["filename"],
        "status": job["status"],
        "chapters_total": job["chapters_total"],
        "chunks_done": job["chunks_done"],
        "chunks_total": job["chunks_total"],
        "error": job["error"],
        "has_output": has_output,
    }
    return json.dumps(payload), 200, {"Content-Type": "application/json"}


@app.route("/jobs/<job_id>/download")
def download(job_id):
    job = db.get_job(job_id)
    if (
        job is None
        or job["status"] != "done"
        or not job["output_path"]
        or not os.path.exists(job["output_path"])
    ):
        return "not found", 404
    name = job["filename"]
    if name.lower().endswith(".pdf"):
        name = name[:-4] + ".m4b"
    else:
        name = name + ".m4b"
    return send_file(job["output_path"], as_attachment=True, download_name=name)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    db.init_db()
    worker.start()
    app.run(host="127.0.0.1", port=8765)
