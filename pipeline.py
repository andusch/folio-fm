import time

import db
import extract


def run_job(job_id):
    db.set_status(job_id, "extracting")
    extract.run(job_id)
    # T03-T05 replace these stub stages with real cleaning, TTS and stitching.
    for status in ("cleaning", "speaking", "stitching"):
        db.set_status(job_id, status)
        time.sleep(0.2)
    db.set_status(job_id, "done")
