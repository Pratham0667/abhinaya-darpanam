# Project Completion and Integration Report

> **Recognition evaluation correction:** the image-level random-split metrics
> in the historical sections below are superseded for generalization claims.
> Exact and perceptual duplicate content crossed those old partitions. The
> current duplicate-grouped test reports 91.54% cosine Top-1, 96.09% Top-3 and
> 90.74% macro-F1, with 83.89% coverage and 97.29% accepted precision at the
> unchanged 0.99 threshold. This split is not performer-independent; no live
> webcam accuracy claim is made. Full results are in
> [`RECOGNITION_TEST_RESULTS.md`](./RECOGNITION_TEST_RESULTS.md).

## Recognition and progress follow-up (2026-12-06)

- Fixed a webcam capture reflection that made the backend landmarks inconsistent with source-image training references. The UI preview remains mirrored, but the submitted frame preserves source orientation.
- On the 1,792-sample held-out validation split, train-only cosine nearest-neighbour search achieved 96.48% raw Top-1 accuracy. The unchanged 0.99 threshold accepted 1,645 samples (91.80% coverage), with 99.27% precision among accepted predictions and an 8.20% rejection rate.
- A synthetic horizontal reflection reduced Top-1 accuracy to 51.95% and coverage to 26.00%; this supports the orientation mismatch as a major root cause but is not a real webcam result.
- Added persisted outcomes and recent-attempt history; the additive migration preserved all 134 existing recognition rows. Progress now excludes uncertain/no-hand outcomes from Learning accuracy and reports average similarity separately.
- Similarity and percentage values share a validated formatter and display two decimal places. Detailed per-class metrics, threshold trade-offs, class coverage and confusion matrix are in `docs/TEST_RESULTS.md`.

## Temporal webcam stabilization follow-up
- Replaced the single backend-frame decision per stable client pose with a configurable multi-frame submission and backend consensus. Defaults are a five-frame window, at least three valid single-hand predictions and 80% agreement; the original 0.99 similarity threshold is unchanged.
- Practice samples locally stable frames at 200 ms intervals; server-side inference remains authoritative. No-hand frames are not votes, and uncertain predictions from valid landmarks still count against agreement. A single high score cannot overrule the window.
- The backend records raw frame results/candidates, consensus counts and representative-frame index with one persisted attempt. The client pauses after a result and collects another window only after Continue.
- Deterministic service fixture: four Aralam scores (99.10%, 99.05%, 99.11%, 99.08%), one Shukatundam score (99.07%), and one no-hand frame. Result: Aralam stabilized at 4/5 valid votes (80%). This verifies consensus mechanics only.
- Verification after final backend edits: backend tests **87 passed**; frontend tests **6 passed**; production build passed. No lint script is defined.
- No temporal webcam dataset or authenticated physical-camera run was available. False-acceptance/rejection rates and actual recognition latency have not been measured. The 0.8-second capture span is the configured interval between five samples, not end-to-end latency; no real-world accuracy or speed improvement is claimed.

## Initial Architecture
Abhinaya Darpanam is a React/Vite frontend with a Flask backend. The backend uses Supabase JWT verification, PostgreSQL/pgvector, OpenCV and MediaPipe. Practice sessions and recognition results are stored in PostgreSQL.

## Initial Audit Findings
- The frontend authentication context existed but was not mounted.
- Protected routes were placeholders.
- Login, registration, dashboard, progress, profile and feedback had incomplete or fake behavior.
- The practice page used camera preview only and did not create sessions or submit landmarks.
- Several frontend services were placeholders.
- Dataset has 30 folders and the backend catalogue has 28 mudras.
- The backend test suite includes manual script files outside `backend/tests`; the executable automated suite is `backend/tests`.

## Dataset Audit
The original dataset images and folder names were not modified. It contains 30 folders mapping to the complete 28-mudra catalogue. `Kapith(1)` maps to Kapith. `kapitha_2`, `Katakamukha_1` and `Katakamukha_2` map to Katakamukha; the `kapitha_2` images use `Katakamukha_3_*` filenames. The source folder `Shanka(1)` now maps to Samdamsha. Its generated class labels were renamed without changing features or filenames: 678 rows total (475 train, 101 validation, 102 test). No missing or extra catalogue classes were found.

The database catalogue IDs are contiguous and all 28 map by name: 1 Alapadmam, 2 Aralam, 3 Ardhachandran, 4 Ardhapathaka, 5 Bramaram, 6 Chandrakala, 7 Chaturam, 8 Hamsapaksha, 9 Hamsasyam, 10 Kangulam, 11 Kapith, 12 Katakamukha, 13 Katrimukha, 14 Mayura, 15 Mrigasirsha, 16 Mukulam, 17 Mushti, 18 Padmakosha, 19 Pathaka, 20 Sarpasirsha, 21 Samdamsha, 22 Shukatundam, 23 Sikharam, 24 Simhamukham, 25 Suchi, 26 Tamarachudam, 27 Tripathaka and 28 Trishulam.

### Samdamsha mapping and history
- Previous catalogue label/slug: `Shanka` / `shanka`.
- Current label/slug: `Samdamsha` / `samdamsha`.
- Catalogue ID: **21**, preserved in place; no duplicate row was added.
- Dataset source folder: `Shanka(1)` → class `Samdamsha`. The original source folder and image filenames remain unchanged.
- Reference image: `frontend/mudra_reference/samdamsha.png`, resolved centrally by the `samdamsha` slug.
- A guarded database migration renamed the existing catalogue row and added a `Shanka` name snapshot to all **12** historical ID-21 prediction records. There were **0** sessions with ID 21 as the target. No recognition rows or foreign keys were deleted or reassigned.
- Dashboard, Learning Mode, feedback and new progress entries use Samdamsha. The 12 historical detections remain labeled Shanka in history to preserve what the old model recorded.

## Frontend Status
- Registration is connected to `POST /api/auth/register`.
- Login is connected to `POST /api/auth/login`.
- Access and refresh tokens are stored by the existing browser-storage auth service.
- Protected routes now require the shared authentication state.
- Logout clears local credentials and updates auth context.
- Dashboard loads real mudra catalogue data and progress.
- Practice loads catalogue mudras and creates Learning/Free sessions. One reusable local MediaPipe Tasks detector samples at 200 ms and checks for four consecutive stable frames; only then does the client send one cropped 4:3 frame to the authenticated backend landmark endpoint and submit its raw 21-point landmarks for shared backend normalization and recognition. Each result pauses inference until Continue; the camera preview remains live without restarting the stream.
- Dashboard Learn actions open direct Learning Mode routes and automatically select the target mudra.
- Practice shows the selected target's reference image, live webcam, explicit recognition outcome and finger-feedback panels.
- Progress loads `/api/progress`.
- Profile supports authenticated profile, password and photo operations through the existing backend integration.
- Feedback is a separate user feedback UI and is not currently backed by a recognition/session endpoint.

## Backend Status
- Flask route map: health, auth, mudras, practice sessions, recognitions, feedback and progress.
- JWT middleware verifies Supabase JWKS, issuer, audience and expiry.
- Practice session create/list/complete/cancel and recognition ownership checks are implemented.
- Landmark payload validation rejects malformed, incomplete, boolean and non-finite values.
- Recognition routes remain consistent with existing tests; the session recognition endpoint is authenticated and ownership-checked.
- The catalogue includes `hands_required` metadata (one for each of the current 28 mudras). Browser and backend detectors can observe up to two hands and report handedness in stable order. The existing trained vector model still consumes one hand only; it refuses a two-hand target instead of reporting a false match.
- Recognition attempt records store a constrained outcome in a dedicated column plus mode, target, candidate/detected label snapshot, hand counts, status, score and feedback details; authenticated user ownership remains tied to the practice session.
- Progress endpoints return real attempt outcomes, learning-only accuracy by date, streaks based on saved-attempt dates and recent session/attempt details.

## Current lifecycle and request-error investigation
The originally referenced browser console screenshot and Network-panel export were not present in this turn's workspace. Therefore the exact runtime session ID, deployed API base URL, actual payload bytes, response bodies, and token claims from that screenshot cannot be independently confirmed. The request contract and failure branches below were verified against the frontend request wrapper and Flask route/service code; bearer values are intentionally never recorded.

| Request | Method and payload | Authentication | Backend response/root cause |
|---|---|---|---|
| `${VITE_API_BASE_URL || http://127.0.0.1:5000}/api/practice/sessions/{id}/cancel` | `PATCH`, JSON `{}` | `Authorization: Bearer <redacted>` from `ad_token` | 404 with `{"status":"error","message":"Practice session not found."}` only when the session is absent or not owned by the authenticated user. Invalid UUID returns 400 with `{"status":"error","message":"Invalid practice session ID."}`. Previously a duplicate cancel or cancelling a terminal session returned 400 with `{"status":"error","message":"Only active practice sessions can be cancelled."}` because only `active` was accepted. Same-terminal repeats now return 200 idempotently; ownership and missing-session 404s remain unchanged. |
| `${VITE_API_BASE_URL || http://127.0.0.1:5000}/api/practice/sessions/{id}/recognitions` | `POST`, `{"landmarks":[[x,y,z], ...],"detected_hand_count":1}` with 21 points | `Authorization: Bearer <redacted>` | 409 with `Recognition results can only be saved to active sessions.` if inactive at initial lookup, or `The session is no longer active. Result was not saved.` if the atomic owner/status-checked insert finds a terminal session. The prior client left its 1.6-second recognition timer running while completion/cancellation was in flight, producing this legitimate race and repeated 409s. |

The prior client stopped its stream after waiting for complete/cancel HTTP responses, had no duplicate-action guard, and did not await in-flight recognition. It also kept retrying after 409. It now stops capture first, aborts in-progress image extraction, waits for an already-submitted recognition request before completing/cancelling, prevents duplicate lifecycle actions, and halts/reconciles on 404/409. Leaving Practice cancels one active session after pending recognition settles. New session creation locks the user's profile row, cancels prior active sessions and inserts the new session in one transaction, preventing concurrent starts from leaving multiple active sessions.

Local MediaPipe Tasks Vision is used only to detect up to two hands and decide when the pose is stable; its coordinates are not sent to the vector recognizer. The browser samples at 200 ms and waits for four stable frames before uploading one centered 4:3 frame to the authenticated existing landmark endpoint. The visible preview is mirrored for user familiarity, but captured pixels are no longer reflected before backend extraction; the previous capture reflection did not match dataset preprocessing. The endpoint uses the persistent, thread-guarded MediaPipe Solutions detector used by dataset preprocessing, returns the 21 raw `[x,y,z]` landmarks in the recognizer's expected order and does not store images. The backend still applies wrist-centered normalization exactly once. The recognizer remains single-hand; current catalogue requirements are all one hand, and a multi-hand requirement is explicitly rejected as unsupported until a compatible training/vector model exists. Similarity remains cosine distance converted to `1 - distance`; the 0.99 threshold and training-only reference search are unchanged.

The feedback generator compares each finger against a median training reference with training-derived tolerances. It does not infer a reliable correction direction and its success status is not proof of actionable feedback. Learning Mode continues to calculate against the selected target, but responses/UI now label the feedback reliability as limited and disclose the limitation.

MediaPipe's NORM_RECT/IMAGE_DIMENSIONS projection warning was reproduced during local extraction and is not suppressed. The original browser screenshot was unavailable, so no claim is made about its OpenGL warning's exact source or whether a specific failing request was eliminated in that browser session.

## API Integrations
- `/api/auth/register`
- `/api/auth/login`
- `/api/mudras`
- `/api/mudras/<id>`
- `/api/hand-landmarks`
- `/api/practice/sessions`
- `/api/practice/sessions/<id>/complete`
- `/api/practice/sessions/<id>/cancel`
- `/api/practice/sessions/<id>/recognitions`
- `/api/progress`

## Security Audit
Findings and fixes:
- Frontend route guards and auth context are now active.
- Supabase service-role keys are not introduced into frontend code.
- Profile/password/photo operations remain authenticated through their backend services.
- Recognition session saves verify session ownership and active status.
- Recognition requests include the hand count and are checked against the selected target; a target requiring two hands cannot pass through the existing single-hand vector model.
- Landmark coordinates are validated for size, type and non-finite values.
- CORS includes Vite development origin and remains configurable.
- Request size limit is configurable with a 5 MB default.
- Recognition session endpoints require bearer JWTs.
- `/api/recognize` remains public for existing standalone validation compatibility; it does not save user data.
- No refresh-token rotation endpoint is implemented yet.
- Supabase JWT verification depends on reachable JWKS and correct environment configuration.

Known security risks:
- No centralized rate limiter is currently implemented.
- Auth and recognition endpoints should receive production rate limiting.
- Browser storage for JWT is vulnerable to XSS; CSP should be added for production.
- The hand-landmark image endpoint requires authentication, enforces the configured 5 MB request limit, decodes images in memory and does not persist uploaded frames.
- Live RLS policy configuration remains unverified; no user access tokens or user-specific history were exposed in verification output.

## Database/RLS Findings
Practice progress uses the authenticated `sub` claim as `user_id`; session models and recognition saves perform ownership checks. The configured database was reachable for the catalogue migration and aggregate verification; RLS policy inspection was not performed and no policies were changed. Production policies should allow authenticated users to read/write only their own rows.

## Recognition Evaluation
- Held-out validation: 1,792 samples across all 28 mudras; training references are restricted to the 8,360 train split vectors.
- Raw Top-1 accuracy: 96.48%; distinct-mudra Top-3 accuracy: 98.49%.
- Frozen threshold: 0.99; accepted predictions: 1,645; coverage: 91.80%; rejection: 8.20%; precision among accepted: 99.27%.
- With threshold 0.98, validation coverage rises to 96.82% but accepted precision drops to 98.21%; the threshold was not lowered.
- Cross-split filename overlap: train/validation 0, train/test 0, validation/test 0.
- All 28 catalogue classes have references in training and validation; training counts range from 130 Hamsapaksha to 778 Katakamukha. No class-specific threshold was introduced due to limited, ungrouped validation data.
- The splits contain 11,944 valid processed landmark vectors from 16,120 source images; Hamsasyam has 420 valid vectors (294 train, 63 validation, 63 test). Per-mudra valid counts and precision/recall/F1/rejection are in `docs/TEST_RESULTS.md`.
- The reported Hamsasyam 97.96% becomes uncertain because 0.9796 is below the unchanged 0.99 acceptance gate. The original live attempt's exact top-three cannot be retrieved from its historical result; a separate held-out Hamsasyam example at 97.806485% ranked Hamsasyam, Padmakosha (97.022498%), then Mrigasirsha (96.797886%) and was also rejected.
- Retrieval now returns the nearest reference for each of three distinct classes. A cold pooled lookup measured 1,982 ms; six warm lookups had 575 ms median. The warm pgvector adapter-registration cost fell to approximately 0.02 ms after one-time per-connection registration. This is retrieval-only, not the reported full 4,738.9 ms API event or a webcam measurement.
- The nearest-reference query scans 8,360 train vectors without a vector index. The frontend suppresses duplicate pose fingerprints and overlapping recognition calls. The `.99` threshold was retained; no retraining or data migration was done for this audit.
- Full per-class accuracy/precision/recall/F1/rejection and the thresholded confusion matrix are recorded in `docs/TEST_RESULTS.md` and `backend/dataset/analysis/validation_confusion_matrix.csv`.
- Synthetic reflection sensitivity: top-1 accuracy fell to 51.95% and 0.99 coverage to 26.00%. This is a transform experiment, not webcam accuracy.
- The image-level split has zero exact `(source_folder, filename)` overlap, but is not grouped by performer/session; near-duplicate leakage remains untested.

## Testing
- Final backend automated suite: `72 passed`.
- Frontend production build passed; `npm test`: `6 passed`. No frontend lint script is defined.
- Dataset-derived evaluation labels were renamed from Shanka to Samdamsha only; scores, vectors and thresholds were not recalculated or changed.
- The additive outcome migration retained all 134 recognition rows and left no outcome null. Progress SQL was run for a non-existing UUID; it returned empty history and unavailable percentages. No real user history was read.
- Earlier browser validation confirmed the direct Learning route, 640×480 preview, Free Practice start and session completion, but it predates the current backend-extraction change.
- No authenticated browser refresh/login test or full webcam/E2E test was run after the current changes; no live webcam accuracy or latency claim is made.

## Run Commands
Backend:
```powershell
cd backend
.\venv\Scripts\python.exe -m flask --app run run
```

Frontend:
```powershell
cd frontend
npm run dev
```

## Manual Verification
1. Start backend and frontend.
2. Register with a real valid email.
3. Confirm email if Supabase confirmation is enabled, then log in.
4. Verify protected routes redirect unauthenticated users to `/login`.
5. Open Dashboard and confirm catalogue/progress come from the backend.
6. Open Practice, choose Learning or Free Practice, start camera, grant permission and place one hand in frame.
7. Hold a one-hand pose steady; confirm a recognition result appears and inference pauses until Continue.
8. Complete or cancel the session and refresh Progress.
9. Open Profile and confirm account details come from the authenticated user.
10. Logout and verify protected pages redirect to login.

## Known Limitations
- Browser camera testing requires HTTPS or localhost.
- Recognition remains a landmark/vector similarity system, not a trained deep-learning classifier.
- The model does not yet support two-hand classification. All 28 current catalogue entries are configured for one hand, including Samdamsha. No two-hand mudra should be represented as recognized until training vectors and comparison logic support both hands.
- The 0.99 threshold is not a calibrated probability.
- Dataset rows are not split by performer/session. Hamsapaksha, Simhamukham, Mrigasirsha, Alapadmam and Hamsasyam have the weakest held-out recall/rejection results; see the per-class table before relying on them for live coaching.
- Finger feedback is statistical and not independently teacher-validated.
- No live webcam test was performed for this final targeted change. UI timing fields are wired but no real browser latency or before/after comparison is claimed.
- Profile/password persistence and webcam operation still require authenticated interactive end-to-end verification.
- Next recognition-quality step: collect and evaluate a performer/session-grouped webcam set, especially for the recurring Kapith/Katakamukha and Tripathaka/Ardhapathaka confusions, before changing the similarity model or threshold.

## Final Assessment
The targeted fixes are implemented; the backend suite, frontend tests and production build pass, and the ID-21 migration was applied and verified. Actual webcam recognition, authenticated interactive E2E, live RLS policy review, production rate limiting and external security assessment remain outstanding.
