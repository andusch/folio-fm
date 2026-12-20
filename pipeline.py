import time

import db


def run_job(job_id):
    # T02-T05 replace these stub stages with real extraction, cleaning, TTS and stitching.
    for status in ("extracting", "cleaning", "speaking", "stitching"):
        db.set_status(job_id, status)
        time.sleep(0.2)
    db.set_status(job_id, "done")
