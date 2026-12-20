import html
import os

from flask import Flask, redirect, request, send_file

import db
import worker

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "data", "uploads")

app = Flask(__name__)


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
    return (
        "<h1>Folio FM</h1>"
        '<form method="post" action="/upload" enctype="multipart/form-data">'
        '<input type="file" name="pdf">'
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
    job_id = db.create_job(pdf.filename)
    pdf.save(os.path.join(UPLOAD_DIR, job_id + ".pdf"))
    return redirect("/jobs/" + job_id)


@app.route("/jobs/<job_id>")
def job_detail(job_id):
    job = db.get_job(job_id)
    if job is None:
        return "not found", 404
    return (
        "<h1>" + html.escape(job["filename"]) + "</h1>"
        "<p>Status: " + html.escape(job["status"]) + "</p>"
        "<p>Progress: {}/{}</p>".format(job["chunks_done"], job["chunks_total"])
        + "<p>Error: " + html.escape(job["error"] or "") + "</p>"
        + '<p><a href="/">&larr; back</a></p>'
    )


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
    db.init_db()
    worker.start()
    app.run(host="127.0.0.1", port=8765)
