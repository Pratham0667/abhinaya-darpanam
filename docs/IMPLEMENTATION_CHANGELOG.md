# Implementation Changelog

## Recognition audit and grouped evaluation
- Added `backend/evaluate_recognition_robustness.py` to audit exact/perceptual duplicates, create a deterministic content-grouped split, compare cosine and supervised feature candidates, and write per-class metrics/confusion matrices.
- Found exact and near-duplicate leakage across the previous random image splits. The earlier 96.48% validation Top-1 / 99.27% accepted-precision figures are retained as history but superseded for generalization claims.
- On the new 1,099-example content-disjoint test, production cosine nearest-reference measured 91.54% raw Top-1, 96.09% Top-3, 90.74% macro-F1, 83.89% coverage, and 97.29% precision among accepted predictions at the unchanged 0.99 threshold.
- An offline RBF SVC with added joint angles and fingertip distances measured 94.54% Top-1 and 94.16% macro-F1 on that test. A separate calibrated confidence threshold had only 4.55% test coverage; the SVC was not integrated into production.
- Added focused tests for duplicate grouping, group-disjoint splitting and derived pose features. Dataset files, database records, production classifier and threshold were not changed.
- Full audit, per-class metrics, confusion matrices, experiment comparison and limitations are in `docs/RECOGNITION_AUDIT.md`, `docs/RECOGNITION_IMPROVEMENT_REPORT.md` and `docs/RECOGNITION_TEST_RESULTS.md`.

## Frontend
- Added MediaPipe Tasks Vision dependency.
- Mounted `AuthProvider`.
- Added protected route guard.
- Implemented real login and registration API calls.
- Fixed registration payload field names and password minimum.
- Implemented access/refresh token browser storage handling.
- Added centralized progress and recognition API services.
- Connected Dashboard to catalogue and progress APIs.
- Replaced static Practice implementation with real session and MediaPipe workflow.
- Connected Progress metrics to `/api/progress`.
- Replaced placeholder Profile with authenticated user details only.
- Added logout context integration.

## Backend
- Added configurable request size limit.
- Added Vite origins to CORS configuration.
- Protected hand-landmark extraction and standalone recognition where appropriate.
- Preserved standalone `/api/recognize` malformed-payload 400 behavior.

## Verification
- Fixed Practice camera preview white-screen/runtime crash caused by an out-of-scope `restartCamera` reference.
- Added direct video stream attachment through the React video ref, metadata playback, and explicit camera preview sizing.
- Browser validation: video `srcObject` active, ready state 4, playing 640x480 frames.

## Learning Mode and Live Recognition
- Dashboard Learn links now route to `/practice/learning/<mudra_id>` and pass mudra state.
- Practice supports direct refresh and invalid target IDs.
- Removed the repeated Learning/target selection form.
- Added automatic active-session reuse for refreshes and automatic Learning Mode session creation.
- Added a dedicated reference-image placeholder panel.
- Rebuilt Practice into information, reference, webcam and recognition panels.
- Added explicit `CORRECT`, `INCORRECT`, `UNCERTAIN`, `NO HAND DETECTED`, and Free Practice outcomes.
- Fixed backend `target_matched` so uncertain predictions are never marked correct.
- Added fingerprint deduplication and a 5-second submission cooldown between repeated landmark frames.
- Added stop/restart camera controls and MediaPipe resource cleanup.
- Added an automated test for uncertain Learning Mode predictions.

## Phase 2: Recognition, Voice, Mobile and Profile
- Ran held-out test and confusion-matrix evaluation on 1792 test samples.
- Preserved the existing 0.99 recognition threshold; no threshold was changed.
- Mobile Practice layout now uses a viewport-sized camera, target overlay, toast, reference toggle and feedback drawer.
- Added browser Web Speech API voice feedback with mute preference, deduplication, debounce and queued-speech cancellation.
- Added finger-wise deviation/tolerance display and honest uncertainty messaging.
- Added authenticated profile GET/PATCH, password update and profile-photo upload/remove backend routes.
- Added profile persistence through `public.profiles.full_name` and Supabase user metadata `avatar_url`.
- Added optional server-only Supabase Storage configuration; no service-role key is used in frontend code.
- Added profile photo validation for MIME type, image decoding and 5 MB maximum size.
- Added profile editing, password and photo frontend controls.
- Backend test suite: 38 passed.
- Frontend production build: passed.
- Dataset folder audit: 30 folders inspected; no external files modified.

## Phase 3: Session lifecycle and recognition pipeline
- Stopped frame capture before complete/cancel and wait for any active recognition request before changing session state.
- Added single-flight camera/session startup, unmount cancellation, recognition-loop shutdown on HTTP errors, and explicit session-state reconciliation.
- Backend session creation now serializes per user and cancels any previous active session in the same transaction.
- Repeated requests to cancel an already-cancelled session or complete an already-completed session are idempotent; opposite terminal transitions return 409, while missing/unowned sessions remain 404.
- Removed the browser Tasks Vision model. Camera frames now go through the authenticated `/api/hand-landmarks` endpoint and the same MediaPipe Solutions pipeline/configuration used for dataset preprocessing.
- Webcam capture is sampled in a centered 4:3 aspect ratio to match the measured 4:3 source images. Recognition still uses the shared wrist-centred 63-value normalization and the existing 0.99 confidence threshold.
- Protected the reusable backend detector against concurrent calls. Landmark images are processed in memory and are not stored.
- Finger feedback now labels its train-reference comparison reliability as limited and explicitly states it cannot determine a dependable correction direction.
- Added session lifecycle, conflict, invalid-ID, hand extraction and feedback reliability tests.
- Added a reproducible final test confusion-matrix CSV output to `backend/evaluate_test.py`.
- Updated React Router to 7.18.7 after the dependency audit reported two high-severity advisories; the subsequent full install audit reported zero vulnerabilities.
- Verification: 53 backend tests passed; frontend production build passed. Static held-out metrics and current webcam limitations are documented in `docs/TEST_RESULTS.md`.

## Final targeted fixes: Samdamsha, event recognition and progress
- Renamed catalogue ID 21 from Shanka to Samdamsha in place, preserving its primary key and foreign keys. Final live verification found 12 ID-21 recognition records; the guarded migration snapshots their historical predicted label as `Shanka`. No sessions targeted ID 21.
- Mapped the Samdamsha slug to `frontend/mudra_reference/samdamsha.png`. Updated the dataset processor mapping `Shanka(1)` → Samdamsha and relabeled 678 generated landmark rows and the matching train/validation/test labels without changing features, source filenames or original images.
- Added catalogue hand-count metadata for all 28 entries (one hand each). MediaPipe browser and backend detectors now accept up to two hands and return stable left/right grouping. The current vector model remains single-hand; no two-hand result is classified or represented as a successful match.
- Added one reusable local browser detector, 200 ms sampled inference and a four-consecutive-frame stability gate. Each stable event extracts one backend-compatible 4:3 frame, sends one authenticated landmark-extraction request followed by one recognition request, then pauses inference until Continue. The camera stream remains available for preview and is not restarted on Continue.
- Free Practice uses the same event gate. Completion, cancellation, stopping the camera and unmount stop capture; terminal session changes wait for any active request, and the backend active-owner check remains intact.
- Recognition responses now include server processing time; the browser reports local detector time, landmark API time, recognition API time and total event time. No real webcam timing was collected in this pass.
- Progress now aggregates persisted sessions and recognition attempts, separates correct/incorrect/uncertain Learning attempts, calculates learning-only accuracy by recognition date, bases streaks on saved attempt dates and lists recent target/detected names and session status. Empty data remains empty.
- Added focused backend hand-count/history tests and frontend pose-stability tests.
- Final verification: 57 backend tests passed, 2 frontend tests passed, frontend production build passed and `npm audit --omit=dev` reported zero vulnerabilities. Real webcam operation remains unverified.

## Recognition orientation, outcomes and score reporting
- Fixed the webcam capture helper to preserve source-image orientation. The preview remains horizontally mirrored for the practitioner, but the pixel frame sent for MediaPipe extraction is no longer reflected relative to the dataset preprocessing path.
- Added a reproducible held-out validation evaluator over the train and validation CSV splits. All 28 catalogue classes have training and validation references; the 0.99 threshold was retained because it yielded 99.27% accepted precision at 91.80% coverage on the validation split. Per-class metrics and the confusion matrix are documented in `docs/TEST_RESULTS.md`.
- A synthetic horizontal reflection of validation landmarks reduced top-1 accuracy to 51.95% and 0.99 coverage to 26.00%, supporting the camera mirroring mismatch as a major source of uncertainty. This is not a real webcam result.
- Added the persisted recognition outcome column through the additive, re-runnable migration `backend/app/database/migrations/002_recognition_result_outcomes.sql`. It backfills existing rows without deleting records; the live migration preserved all 134 recognition rows.
- Learning outcomes are saved as `correct`, `incorrect`, `uncertain` or `no_hand_detected` based on the validated backend recognition state and target comparison. Confident Free Practice results use `recognized` because that mode has no target to pass or fail against.
- A stable-pose event for which backend landmark extraction finds no hand is now saved as `no_hand_detected`. Ordinary empty camera frames before an attempt do not create repeated history rows.
- Progress now uses persisted outcomes, excludes uncertain/no-hand attempts from learning accuracy, returns all-time average valid similarity separately, and includes an attempt history with outcome, score, mode, target, detection and session association.
- Added one shared frontend percentage formatter. Similarity fractions and percentage-unit statistics are validated and shown with two decimals; missing/invalid values display an em dash. The score label is `Similarity`.
- Hardened split/evaluation CSV readers for UTF-8 BOM input after reproducing the `mudra` header parsing failure.
- Verification after these changes: `.\venv\Scripts\python.exe -m pytest -v tests\` from `backend` (64 passed), 6 frontend tests and the frontend production build passed. No frontend lint script is defined; interactive webcam and authenticated browser-refresh checks remain outstanding.

## Feedback threshold CSV recovery
- Root cause: `backend/dataset/analysis/feedback_thresholds.csv` contains a UTF-8 BOM before its first header, `mudra`. `feedback_generator.py` opened it as plain UTF-8, causing `csv.DictReader` to expose `\ufeffmudra`; the required `mudra` header therefore appeared missing. The other required fields (`finger`, `train_95th_percentile`) were present.
- Kept the existing module-relative absolute path to the CSV; it does not depend on process working directory and has no path environment-variable override.
- Switched loading to BOM-aware UTF-8, improved diagnostics for missing/duplicate headers and invalid/incomplete rows, and validate all 28 supported mudras × five finger thresholds. The existing calibrated values were preserved.
- Isolated optional feedback generation from recognition: failures are logged and surfaced as `feedback.status = unavailable` with no finger advice, while the actual recognition outcome is still persisted and returned. The Practice UI explicitly says finger feedback is temporarily unavailable and recognition is unaffected. The standalone feedback endpoint returns HTTP 503 for invalid/unavailable threshold configuration.
- Added tests for loading the actual CSV from a different working directory, complete catalogue coverage, missing columns/file, finger feedback generation, and Learning/Free Practice recognition continuity during feedback failure.
- Verification: backend suite **69 passed** (14 existing deprecation warnings); frontend build passed and **6 tests passed**.
- The authenticated live Practice page and physical webcam were not exercised, so end-to-end/live-page behavior remains unverified.

## Recognition candidates and retrieval latency
- Confirmed the live uncertainty rule is the existing global `0.99` similarity threshold: a 97.96% score is below it and therefore remains uncertain. The exact top-three for the user's historic webcam attempt cannot be recovered because its old result did not persist candidates or source landmarks; no result ID was provided.
- Updated nearest-reference retrieval to return the closest reference per distinct mudra, so uncertain results can show three genuinely different candidate classes rather than three samples from one class. The UI labels these as candidates, not accepted predictions.
- Refreshed held-out validation: distinct-class Top-3 is 98.49%; the unchanged 0.99 rule has 91.80% coverage and 99.27% accepted precision. Hamsasyam has 294 train refs, 63 validation samples and 63 test samples; at 0.99 its validation recall is 85.71%, precision 100.00%, F1 92.31% and rejection 14.29%. No global or per-class threshold was lowered.
- Audited all 28 mappings and 11,944 valid processed landmark vectors from 16,120 source images. Hamsasyam has 420 valid vectors. Training and webcam feature extraction share the same 63-landmark ordering and wrist/scale normalization; the prior webcam reflection mismatch remains fixed. Image-level splits are not performer/session-grouped.
- Added lazy connection pooling and per-live-connection pgvector type registration caching. Successful read-only vector queries commit before returning the lease; retrieval timing reports connection acquire, adapter registration, vector query/fetch and release. A cold retrieval measured 1,982 ms; six warm retrievals measured 575 ms median. This is not a full API or webcam measurement.
- The database query still scans 8,360 train references without a vector index. The frontend already prevents overlapping recognition calls and repeated pose fingerprints. No retraining, threshold change, or database data migration was performed for this audit.
- Verification: backend tests **72 passed**; frontend production build passed and **6 tests passed**. Authenticated live Practice and physical webcam behavior were not tested.

## Consecutive webcam prediction stabilization
- Added configurable frame-window, minimum-valid-frame and agreement settings (defaults: 5 frames, 3 valid landmark frames, 80% agreement). The existing 0.99 similarity threshold remains unchanged.
- Practice samples locally stable frames at 200 ms intervals and submits one authenticated multipart frame-window request. The backend extracts its model-compatible landmarks, performs batched nearest-reference retrieval, applies temporal agreement and persists one result per window.
- No-hand frames are excluded from voting; uncertain valid-landmark predictions remain in the agreement denominator. A single high similarity cannot override conflicting frames. The accepted score remains the representative raw frame similarity, not calibrated confidence.
- Persisted raw frame results/candidates, agreement counts and representative frame index. Representative landmarks now come from exactly the selected frame, avoiding same-score ties choosing a different frame for feedback.
- The client prevents overlapping requests, resets the window on target/camera/Continue changes and pauses after a returned outcome until Continue. Automated sequence checks cover Aralam against a Shukatundam vote, reverse consensus, unstable evidence, no-hand exclusion and the 28-label stabilizer contract.
- Verification: backend suite **87 passed**; frontend tests **6 passed**; production build passed. No lint script is defined. The sequence outcomes are deterministic unit/service fixtures, not a held-out temporal or webcam evaluation.
- Temporal false-acceptance/rejection rates and actual end-to-end latency are unmeasured. The configured five-frame window spans approximately 0.8 seconds from first to last sample at 200 ms intervals; no real-world accuracy or performance improvement is claimed.

## Pathaka/Aralam high-score confusion audit
- Re-audited all dataset folder mappings, processed row labels, stored reference IDs/vectors, shared landmark normalization and the production top-class decision. No Pathaka/Aralam label, mapping, vector or preprocessing mismatch was found.
- Reproduced the comparison on the content-disjoint grouped test. The full 28-class production baseline had no Pathaka↔Aralam confusion, although it did accept two Pathaka samples as other mudras and one Aralam sample as Hamsasyam. A binary Pathaka-versus-Aralam-only diagnostic confused two Aralam examples as Pathaka; both scores were below the production 0.99 acceptance cutoff.
- Evaluated a validation-selected top-two margin separately. It raised accepted precision from 97.29% to 99.51% on test, but reduced Pathaka recall from 88.10% to 21.43%. The candidate was not deployed because its coverage loss is excessive and the user's actual webcam runner-up score is unavailable.
- Production recognition, the 0.99 threshold, dataset, database records and Learning Mode target comparison remain unchanged. The reported live Pathaka→Aralam event cannot be reproduced without its saved landmarks/frame or attempt ID; no claim that this exact issue is fixed is made.
- Added separate margin-experiment confusion matrices, predictions and per-class metric outputs, plus a focused test of the offline margin calculation. Details and limits are in `docs/PATHAKA_ARALAM_RECOGNITION_AUDIT.md` and `docs/RECOGNITION_TEST_RESULTS.md`.
