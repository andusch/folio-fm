import logging
import threading
import time

import db
import pipeline

log = logging.getLogger("folio.worker")


def _loop():
    db.requeue_unfinished()
    while True:
        job_id = db.claim_next_queued()
        if job_id is None:
            time.sleep(1)
            continue
        try:
            pipeline.run_job(job_id)
        except Exception:
            # Full exception text can carry local paths and tool output, so
            # it goes to the server log only. The job row gets a generic
            # message that is safe to show on the job page.
            log.exception("job %s failed", job_id)
            db.set_status(job_id, "error", error="processing failed; see server logs")


def start():
    thread = threading.Thread(target=_loop, daemon=True)
    thread.start()
