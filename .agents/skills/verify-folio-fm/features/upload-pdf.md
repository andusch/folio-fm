# Upload a PDF

Upload a PDF lets a user send a PDF through the home page form and receive a job page for it. A successful upload stores the file and creates a job row; a missing file is rejected.

## Sub-features

- `upload-success` stores the PDF and redirects to the new job page.
- `upload-no-file` rejects a POST without the `pdf` field with status 400.
- `upload-side-effects` creates `data/uploads/<id>.pdf` and a `jobs` row.

## How to get to it (user POV)

- Open `http://127.0.0.1:8765/`, choose a file in the `pdf` input, and press `Upload`.

## Driving it with curl

Preconditions:

- The app is healthy per SKILL.md Doctor.
- A sample PDF exists at `/tmp/verify-sample.pdf`.

- **Upload.** Send the file. Run `curl -s -D - -o /dev/null -F "pdf=@/tmp/verify-sample.pdf;type=application/pdf" http://127.0.0.1:8765/upload`. Expect status `302` and a `Location: /jobs/<id>` header. Save the id.
- **Reject missing file.** Run `curl -s -o /dev/null -w '%{http_code}' -X POST http://127.0.0.1:8765/upload`. Expect `400`.
- **Confirm side effects.** Run `ls data/uploads/<id>.pdf` and `python3 -c "import db; print(dict(db.get_job('<id>')))"`. Expect the file to exist and the row to show the uploaded filename with status `queued`, `extracting`, or later.

## Gotchas

- The multipart field must be named exactly `pdf`. Another name returns 400.
- The content type is not validated; any file is accepted as `application/pdf`.
- The id in the redirect is the only handle for the job. Save it before the next step.
