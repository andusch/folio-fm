#!/usr/bin/env bash
# One full verification pass for Folio FM: launch, doctor, drive the upload
# feature end to end, capture evidence, tear down.
# Usage: bash helpers/drive.sh RUN_ID   (run from the project root)
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(cd "$SKILL_DIR/../../.." && pwd)"
RUN_ID="${1:-run-$(date +%s)}"
EV="$SKILL_DIR/evidence/$RUN_ID"
SAMPLE="/tmp/verify-sample-$RUN_ID.pdf"
PID_FILE="/tmp/folio-verify-$RUN_ID.pid"
LOG_FILE="/tmp/folio-verify-$RUN_ID.log"

mkdir -p "$EV"
cd "$ROOT"

python3 "$SKILL_DIR/helpers/make_sample_pdf.py" "$SAMPLE"

python3 app.py > "$LOG_FILE" 2>&1 &
PID=$!
echo "$PID" > "$PID_FILE"
trap 'kill "$PID" 2>/dev/null || true; rm -f "$PID_FILE" "$SAMPLE"' EXIT

# Doctor: wait for readiness, then require 200 and the app identity.
CODE="000"
for _ in $(seq 1 30); do
  CODE=$(curl -s -o "$EV/doctor_body.html" -w '%{http_code}' http://127.0.0.1:8765/ || true)
  [ "$CODE" = "200" ] && break
  sleep 0.5
done
echo "$CODE" > "$EV/doctor_code.txt"
if [ "$CODE" != "200" ] || ! grep -q "Folio FM" "$EV/doctor_body.html"; then
  echo "doctor failed: code=$CODE" >&2
  cp "$LOG_FILE" "$EV/server.log"
  echo "$EV" >&2
  exit 1
fi
echo "ok" > "$EV/doctor.txt"
cp "$LOG_FILE" "$EV/server.log"

# Drive the upload-pdf feature.
LOC=$(curl -s -D - -o /dev/null \
  -F "pdf=@$SAMPLE;type=application/pdf" http://127.0.0.1:8765/upload \
  | tee "$EV/upload_headers.txt" \
  | grep -i '^location:' | tr -d '\r' | awk '{print $2}')
echo "$LOC" > "$EV/job_path.txt"
JID=$(basename "$LOC")

# Negative case: POST without the pdf field must be 400.
curl -s -o /dev/null -w '%{http_code}' -X POST http://127.0.0.1:8765/upload \
  > "$EV/upload_no_file_code.txt"

# Poll the job page to a terminal state.
i=0
while [ "$i" -lt 60 ]; do
  i=$((i + 1))
  curl -s "http://127.0.0.1:8765$LOC" > "$EV/job_page_poll_$i.html"
  S=$(grep -o 'Status: [a-z]*' "$EV/job_page_poll_$i.html" | head -1 || true)
  case "$S" in *done*|*error*) break ;; esac
  sleep 5
done
curl -s "http://127.0.0.1:8765$LOC" > "$EV/job_page_final.html"
grep -o 'Status: [a-z]*' "$EV/job_page_final.html" | head -1 > "$EV/final_status.txt" || true

# Side-effect evidence.
python3 -c "import db; print(dict(db.get_job('$JID')))" > "$EV/job_row.txt" 2>&1 || true
ls -la "$ROOT/data/uploads" > "$EV/uploads_ls.txt"
ls -la "$ROOT/data/jobs/$JID" > "$EV/jobdir_ls.txt" 2>&1 || true
ls "$ROOT/data/jobs/$JID/chapters" > "$EV/chapters_ls.txt" 2>&1 || true
ls "$ROOT/data/jobs/$JID/cleaned" > "$EV/cleaned_ls.txt" 2>&1 || true
curl -s http://localhost:11434/api/ps > "$EV/ollama_ps.txt" 2>&1 || true

echo "$EV"
