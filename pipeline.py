import clean
import db
import extract
import tts


def run_job(job_id):
    db.set_status(job_id, "extracting")
    extract.run(job_id)
    db.set_status(job_id, "cleaning")
    clean.run(job_id)
    db.set_status(job_id, "speaking")
    tts.run(job_id)
    db.set_status(job_id, "stitching")
    db.set_status(job_id, "done")
