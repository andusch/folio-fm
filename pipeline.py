import time

import clean
import db
import extract


def run_job(job_id):
    db.set_status(job_id, "extracting")
    extract.run(job_id)
    db.set_status(job_id, "cleaning")
    clean.run(job_id)
    # T04-T05 replace these stub stages with real TTS and stitching.
    for status in ("speaking", "stitching"):
        db.set_status(job_id, status)
        time.sleep(0.2)
    db.set_status(job_id, "done")
