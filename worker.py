import threading
import time

import db
import pipeline


def _loop():
    db.requeue_unfinished()
    while True:
        job_id = db.claim_next_queued()
        if job_id is None:
            time.sleep(1)
            continue
        try:
            pipeline.run_job(job_id)
        except Exception as exc:
            db.set_status(job_id, "error", error=str(exc))


def start():
    thread = threading.Thread(target=_loop, daemon=True)
    thread.start()
