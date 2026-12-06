# Recognition API Failure Investigation

## Status

The reported `Failed to fetch` error was **not reproduced**, and the real
authenticated webcam request has **not been verified**. Therefore the incident
cannot yet be declared fixed.

## Findings

- The frontend base URL is `http://127.0.0.1:5000` from
  `frontend/.env`; the active Vite page is `http://localhost:5173`.
- The backend's default CORS allowlist includes that Vite origin. From the
  running local backend, `/api/health` returned HTTP 200, the authenticated
  recognition route's browser preflight returned HTTP 200 with the expected
  CORS headers, and an unauthenticated POST returned the expected HTTP 401
  JSON response. A browser-origin fetch from the local page produced the same
  results. The local base URL and CORS setup therefore work in this
  environment.
- The live Practice client currently posts a multipart window of JPEG frames to
  `/api/practice/sessions/<id>/recognitions/stabilized`; it does **not** post
  landmark JSON. The backend decodes each image and MediaPipe returns 21
  `[x, y, z]` points for a detected hand. The separate JSON recognition route
  validates exactly 21 finite numeric triples. Validation and recognition
  thresholds were not weakened.
- An HTTP error from the backend is parsed and surfaced with its status and
  response body. A browser's literal `Failed to fetch` means `fetch` did not
  produce an HTTP response; it is consistent with network, CORS, or transport
  failure, rather than a classifier rejection. The captured backend health and
  CORS probes do not reproduce the user's failure. No authenticated request
  trace, failing browser Network entry, or contemporaneous backend log was
  available to identify which transport cause occurred.
- `Practice.jsx` already guards recognition with a synchronous in-flight ref,
  pauses the recognition loop after a failed request, and does not stop the
  camera stream in its request-error handler. There was no request timeout.
  Backend recognition exceptions are logged; authentication verification's
  unexpected exceptions were previously returned as a generic 401 without a
  server-side log.

## Changes

- Added a 30-second timeout for the stabilized recognition upload. It covers
  both waiting for response headers and reading the response body. No automatic
  retry was added.
- Practice now distinguishes timeout, network failure, expired/invalid
  authentication, invalid payload, missing/inactive session and server errors.
  The camera remains active after an individual request failure, and the UI
  waits for user action rather than retrying continuously.
- A successful HTTP response with an unexpected outcome is retained in the
  result state and reported as an unsupported saved outcome rather than being
  discarded as a fetch error or mislabeled `UNCERTAIN`.
- Added server-side exception logging for unexpected authentication/JWKS
  verification failures without logging bearer tokens.
- Added frontend tests for timeout and error classification, and backend route
  tests for a valid authenticated 21-point payload, invalid point count,
  missing session and expired authentication.

## Verification

- Backend: `.\venv\Scripts\python.exe -m pytest -v tests\` from `backend` —
  **91 passed**, 14 existing Matplotlib/PyParsing deprecation warnings.
- Frontend: `npm test` — **9 passed**.
- Frontend: `npm run build` — **passed**.
- Local live API probes: health HTTP 200; browser-origin CORS preflight HTTP
  200; unauthenticated recognition HTTP 401 with JSON. These establish
  connectivity and CORS only, not a successful authenticated recognition.
- Authenticated live webcam recognition has not been tested because the
  available browser context is signed out and no physical-camera recognition
  attempt or user credentials were available. No credentials were requested or
  logged.

## Remaining action

The exact originating transport failure remains unconfirmed. Verify a real
authenticated Learning Mode attempt in the user's browser. If it still fails,
capture the request URL, browser Network error/response status, page origin and
matching backend traceback; redact bearer tokens and personal data. Do not
interpret a passed health check or successful webcam hand detection as proof
that recognition succeeded.
