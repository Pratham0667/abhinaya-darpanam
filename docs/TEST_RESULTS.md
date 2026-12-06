# Test Results

> **Current recognition evaluation:** the image-level random-split recognition
> figures later in this document are historical and superseded. The audit
> found exact and perceptual duplicate components crossing those splits. Use
> [`RECOGNITION_TEST_RESULTS.md`](./RECOGNITION_TEST_RESULTS.md) for the
> duplicate-grouped evaluation, per-class results, confusion matrices and
> limitations. That split is content-disjoint, not performer-independent.

## Recognition robustness audit verification (2026-12-06)

- Dataset audit: 16,120 source images inspected; all decoded at 666×500. There
  are 11,944 valid processed landmark rows, 4,176 source images without a
  feature row, 1,309 exact-duplicate groups, and 972 perceptual duplicate
  components crossing old split partitions. One 18-file Aralam/Shukatundam
  label-conflict group was excluded without relabelling or deleting source
  data.
- Grouped evaluation: 5,115 train / 1,098 validation / 1,099 test samples,
  all 28 labels in each partition; duplicate content components are isolated
  between partitions. Performer metadata is unavailable, so this is not a
  performer-independent test.
- Production cosine baseline on test: Top-1 91.54%, Top-3 96.09%, macro-F1
  90.74%; at the existing 0.99 threshold coverage 83.89%, accepted precision
  97.29%, rejection 16.11%.
- The feature-rich RBF SVC achieved 94.54% raw Top-1, 97.45% Top-3 and 94.16%
  macro-F1 on the same content-disjoint test. Its independently calibrated
  ≥99%-precision policy had only 4.55% test coverage; it was not deployed.
- Threshold exploration selected cutoffs on validation only. A 99% validation
  precision target chose 0.996304 and had 99.05% test precision at 66.97%
  test coverage; the production 0.99 cutoff remains unchanged.
- Python compilation passed for the evaluator and focused tests. The evaluator
  completed and wrote duplicate audit, grouped class counts, baseline/SVC
  confusion matrices, per-class metrics, predictions, model comparison and
  threshold-calibration artifacts under `backend/dataset/analysis/`.
- Backend: `.\venv\Scripts\python.exe -m pytest -v tests\` — **75 passed**,
  14 existing Matplotlib/PyParsing deprecation warnings.
- Frontend: `npm test` — **6 passed**; `npm run build` — **passed**. No lint
  script is defined.
- No production classifier, database vector or similarity threshold was
  changed. No live authenticated webcam test or performer-independent
  evaluation was available; no live accuracy or latency improvement is
  claimed.

## Feedback-threshold incident follow-up (2026-12-06)

- The expected file exists at `backend/dataset/analysis/feedback_thresholds.csv`; the loader resolves it from the absolute backend project path derived from `feedback_generator.py`. No environment variable or current-working-directory-relative path selects it.
- The CSV has all intended columns: `mudra`, `finger`, `train_samples`, `validation_samples`, `train_median_deviation`, `train_95th_percentile`, `validation_flagged`, and `validation_flagged_percent`. The first header is prefixed by a UTF-8 BOM, so the old `encoding="utf-8"` parser exposed it as `\ufeffmudra`. This made the required `mudra` header appear missing; `finger` and `train_95th_percentile` were present.
- The parser now uses `utf-8-sig`, reports missing/duplicate columns and invalid rows with the file path, and verifies all 28 catalogue mudras have all five finger threshold records (140 mudra/finger entries). The original threshold values were not recalculated, replaced or changed for this fix.
- Optional finger feedback errors are logged and saved/displayed as `unavailable`; they no longer discard the independently computed recognition. Learning and Free Practice outcomes are covered.
- Backend: **69 passed**, including loading the real BOM-prefixed file from a different current directory, catalogue coverage, malformed/missing CSV, finger feedback generation, and recognition continuity in both practice modes. 14 existing deprecation warnings remain.
- Frontend production build passed; frontend tests: **6 passed**.
- **The live authenticated Practice page and physical webcam were not tested in this environment. Therefore the application-level/live-page fix is not claimed as verified.** Backend and UI code paths are covered by automated tests/build only.

## Current verification

- Backend: `.\venv\Scripts\python.exe -m pytest -v tests\` from `backend` — **87 passed** after temporal stabilization changes.
- Frontend: `npm run build` — **passed**.
- Frontend: `npm test` — **6 passed** (camera orientation, percentage formatting and pose stability).
- Frontend lint: no lint script is defined in `frontend/package.json`.
- Existing Matplotlib/PyParsing deprecation warnings remain. MediaPipe emits its initialization warnings; they were not suppressed.
- Database migration `002_recognition_result_outcomes.sql` was applied after inspecting the existing schema. All 134 recognition rows were retained and every row received an outcome.
- The new progress SQL was executed for a random non-existing user ID; it returned zero attempts and `null` accuracy/similarity rather than invented percentages.
- No authenticated browser refresh/login test or real webcam test was performed.

## Temporal recognition stabilization verification

- Configuration exercised: five-frame default window, minimum three valid
  landmark predictions, 0.80 agreement, and unchanged 0.99 per-frame similarity
  threshold.
- Deterministic service fixture raw sequence: Aralam 99.10%, no hand, then
  Shukatundam 99.07%, Aralam 99.05%, Aralam 99.11%, Aralam 99.08%. Five frames
  had valid landmarks; Aralam stabilized with 4/5 votes (80%), using the
  representative frame with 99.10% similarity. This validates consensus
  handling, not classifier accuracy.
- Focused tests also cover Shukatundam consensus, a conflicting high score,
  uncertainty/insufficient evidence, no-hand-only windows, and the stabilizer
  contract for all 28 labels. No temporal held-out dataset was available.
- The default five-frame collection spans four 200 ms intervals (about 0.8
  seconds between first and last sample). This is a configured sampling span,
  not measured end-to-end latency.
- False-acceptance rate, population rejection rate, actual frames-to-acceptance
  and before/after live latency are **not measured**. Authenticated live
  Practice and physical webcam testing remain outstanding; no real-world
  recognition or speed improvement is claimed.

## Pathaka/Aralam audit follow-up

- The grouped held-out test found no Pathaka↔Aralam confusion under the
  production 28-class rule. Pathaka: 37/42 accepted correctly, 3 uncertain,
  and 2 accepted as other classes. Aralam: 36/44 accepted correctly, 7
  uncertain, and 1 accepted as Hamsasyam.
- A binary-only Pathaka-versus-Aralam diagnostic produced 2 Aralam→Pathaka
  errors and no Pathaka→Aralam errors; both wrong scores were below 0.99 and
  would be rejected by the production cutoff. It does not reproduce the
  reported webcam example.
- A separately evaluated top-two margin raised accepted precision on test
  from 97.29% to 99.51%, but reduced Pathaka recall from 88.10% to 21.43%;
  it was not deployed. Detailed results, top-three examples, matrix artifacts
  and the exact-event limitation are in
  [`PATHAKA_ARALAM_RECOGNITION_AUDIT.md`](./PATHAKA_ARALAM_RECOGNITION_AUDIT.md).
- Backend tests: **93 passed** (14 existing deprecation warnings). Frontend:
  **9 tests passed**, production build passed. No live webcam test was
  performed, so the exact user-reported event remains unverified.

## Dataset and reference coverage

- The dataset has 30 source-folder mappings for the complete 28-mudra catalogue. `kapitha_2`, `Katakamukha_1` and `Katakamukha_2` map to Katakamukha; `Shanka(1)` maps to Samdamsha; `Pathaka(1)` maps to Pathaka.
- `train.csv`: 8,360 vectors; `validation.csv`: 1,792; `test.csv`: 1,792.
- Exact `(source_folder, filename)` overlap across each split pair is zero.
- All 28 catalogue mudras have training and validation references in both the CSV splits and `public.reference_samples`. Training coverage ranges from 130 Hamsapaksha references to 778 Katakamukha references. Validation coverage ranges from 28 to 166 samples per mudra.
- The three split CSVs contain 11,944 valid processed landmark vectors from 16,120 source images. Counts below are valid feature rows across train, validation and test; they are not counts of raw images.

| Mudra | Valid vectors | Mudra | Valid vectors |
|---|---:|---|---:|
| Alapadmam | 275 | Aralam | 505 |
| Ardhachandran | 454 | Ardhapathaka | 404 |
| Bramaram | 370 | Chandrakala | 429 |
| Chaturam | 397 | Hamsapaksha | 185 |
| Hamsasyam | 420 | Kangulam | 325 |
| Kapith | 449 | Katakamukha | 1,111 |
| Katrimukha | 417 | Mayura | 488 |
| Mrigasirsha | 262 | Mukulam | 306 |
| Mushti | 408 | Padmakosha | 399 |
| Pathaka | 406 | Samdamsha | 678 |
| Sarpasirsha | 359 | Shukatundam | 411 |
| Sikharam | 461 | Simhamukham | 380 |
| Suchi | 403 | Tamarachudam | 385 |
| Tripathaka | 403 | Trishulam | 454 |

- CSV readers used by the split import/evaluation scripts now accept the UTF-8 BOM present in the current split files; this fixed the previous `KeyError: 'mudra'` that stopped validation evaluation.
- Splits are image-level random/stratified, not performer- or capture-session-grouped. Near-duplicate or shared-capture leakage has not been ruled out.

## Held-out validation results

Evaluation uses only train-split vectors as nearest-neighbour references and the 1,792 held-out validation vectors as queries. Cosine similarity is `1 - pgvector cosine distance`; scores are kept in the 0–1 range. The production acceptance threshold remains **0.99**; it was not lowered.

| Metric | Result |
|---|---:|
| Top-1 accuracy before rejection | 96.48% |
| Top-3 accuracy, distinct mudras | 98.49% |
| Accepted predictions | 1,645 / 1,792 |
| Coverage | 91.80% |
| Uncertain/rejection rate | 8.20% |
| Precision among accepted predictions | 99.27% |

Validation threshold trade-off (not a separate test set):

| Similarity threshold | Coverage | Accepted precision | Rejection rate |
|---:|---:|---:|---:|
| 0.95 | 99.72% | 96.75% | 0.28% |
| 0.96 | 99.27% | 97.02% | 0.73% |
| 0.97 | 98.66% | 97.45% | 1.34% |
| 0.98 | 96.82% | 98.21% | 3.18% |
| 0.99 | 91.80% | 99.27% | 8.20% |

The existing 0.99 threshold favors precision over coverage; lower thresholds were not adopted. Per-class thresholds were not introduced: the current validation set is not performer-grouped, several per-class samples are small, and a class-specific cut would be prone to overfitting. A similarity score is not a calibrated probability or a guarantee of correctness.

Per-mudra metrics below use **raw top-1 accuracy before rejection** and then **precision, recall, F1 and rejection rate after applying 0.99**. Rejected samples count against recall (as false negatives), not as successful predictions.

| Mudra | Train refs | Validation n | Raw top-1 | Precision | Recall | F1 | Rejection |
|---|---:|---:|---:|---:|---:|---:|---:|
| Alapadmam | 192 | 42 | 92.86% | 100.00% | 83.33% | 90.91% | 16.67% |
| Aralam | 353 | 76 | 96.05% | 95.71% | 88.16% | 91.78% | 11.84% |
| Ardhachandran | 318 | 68 | 100.00% | 100.00% | 98.53% | 99.26% | 1.47% |
| Ardhapathaka | 283 | 60 | 93.33% | 93.22% | 91.67% | 92.44% | 6.67% |
| Bramaram | 259 | 55 | 96.36% | 100.00% | 94.55% | 97.20% | 5.45% |
| Chandrakala | 300 | 64 | 98.44% | 100.00% | 96.88% | 98.41% | 3.13% |
| Chaturam | 278 | 59 | 100.00% | 100.00% | 98.31% | 99.15% | 1.69% |
| Hamsapaksha | 130 | 28 | 82.14% | 100.00% | 67.86% | 80.85% | 28.57% |
| Hamsasyam | 294 | 63 | 90.48% | 100.00% | 85.71% | 92.31% | 14.29% |
| Kangulam | 227 | 49 | 95.92% | 100.00% | 91.84% | 95.74% | 8.16% |
| Kapith | 314 | 67 | 98.51% | 100.00% | 95.52% | 97.71% | 4.48% |
| Katakamukha | 778 | 166 | 96.39% | 100.00% | 89.76% | 94.60% | 10.24% |
| Katrimukha | 292 | 63 | 100.00% | 100.00% | 93.65% | 96.72% | 6.35% |
| Mayura | 342 | 73 | 95.89% | 98.48% | 89.04% | 93.53% | 9.59% |
| Mrigasirsha | 183 | 40 | 100.00% | 97.06% | 82.50% | 89.19% | 17.50% |
| Mukulam | 214 | 46 | 100.00% | 100.00% | 97.83% | 98.90% | 2.17% |
| Mushti | 286 | 61 | 96.72% | 100.00% | 91.80% | 95.73% | 8.20% |
| Padmakosha | 279 | 60 | 100.00% | 100.00% | 93.33% | 96.55% | 6.67% |
| Pathaka | 284 | 61 | 98.36% | 98.33% | 96.72% | 97.52% | 1.64% |
| Samdamsha | 475 | 101 | 99.01% | 100.00% | 99.01% | 99.50% | 0.99% |
| Sarpasirsha | 251 | 54 | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% |
| Shukatundam | 288 | 62 | 93.55% | 100.00% | 90.32% | 94.92% | 4.84% |
| Sikharam | 323 | 69 | 100.00% | 100.00% | 88.41% | 93.85% | 11.59% |
| Simhamukham | 266 | 57 | 96.49% | 100.00% | 75.44% | 86.00% | 24.56% |
| Suchi | 282 | 61 | 98.36% | 100.00% | 90.16% | 94.83% | 9.84% |
| Tamarachudam | 269 | 58 | 93.10% | 100.00% | 91.38% | 95.50% | 8.62% |
| Tripathaka | 282 | 61 | 90.16% | 100.00% | 86.89% | 92.98% | 6.56% |
| Trishulam | 318 | 68 | 91.18% | 96.67% | 85.29% | 90.63% | 13.24% |

The thresholded validation confusion matrix, including an explicit `UNCERTAIN` column, is saved in `backend/dataset/analysis/validation_confusion_matrix.csv`; row-level decisions are in `backend/dataset/analysis/validation_predictions.csv`.

## Hamsasyam rejection and retrieval/latency audit

- Production acceptance is still `similarity_score >= 0.99`. The reported `0.9796` is a fraction (97.96%), so it is 0.0104 below the cutoff and is rejected as `UNCERTAIN`; hand detection alone does not accept a pose.
- The exact top-three classes for the reported live attempt cannot be reconstructed from its score or the historical result record: that response did not persist the landmarks or candidate list, and no recognition-result ID was supplied. The following is a separate held-out validation example, not the user's webcam attempt: Hamsasyam scored 97.806485%, with Padmakosha at 97.022498% and Mrigasirsha at 96.797886%. It was rejected by the same 0.99 threshold.
- Hamsasyam has 294 train references, 63 validation samples and 63 test samples. Its validation raw Top-1 is 90.48%; at 0.99, precision is 100.00%, recall is 85.71%, F1 is 92.31% and rejection is 14.29%. Lowering only its cutoff to 0.97 would accept 57/63 Hamsasyam validation samples with 100% observed precision, but this small image-level, non-performer-grouped split is not sufficient evidence for a reliable per-class threshold. No threshold was changed.
- The evaluator now ranks **distinct mudras** by each class's nearest train-reference similarity rather than returning several nearby reference images from the same class. The live response exposes these candidates as candidates, not accepted predictions. This improves explainability but does not change the acceptance decision or claim accuracy improvement.
- Audit found 30 source folders mapped to the 28 catalogue classes; all classes have train/validation/test rows and DB train references match the split data. `kapitha_2`, `Katakamukha_1` and `Katakamukha_2` intentionally map to Katakamukha. Hamsasyam's 420 valid rows are 294 train, 63 validation and 63 test. The 4,176 source images without valid feature rows were not attributed to per-image failure reasons by the existing processor, so their exact causes cannot be claimed.
- Training and webcam extraction use MediaPipe hand landmarks in the same 63-coordinate order and wrist-centred/scale-normalized feature path. The earlier capture reflection mismatch was fixed; the preview remains mirrored, while captured pixels preserve source orientation. No left/right or rotation canonicalization is applied.
- A score/margin sweep did not justify changing the global rule. On validation, 0.99 alone gives 91.80% coverage and 99.27% accepted precision; requiring a 0.005 top-class margin reduces coverage to 84.10% for 99.80% precision. The trade-off is not an across-the-board improvement.

### Retrieval latency measurement

- The previous direct-connect probe measured database connection acquisition at about 1,078 ms median and nearest-reference searches at about 1,277 ms median (three samples). `EXPLAIN ANALYZE` showed a sequential scan over 8,360 train references; the query plan had no vector index.
- With the current pooled implementation, one cold request measured 1,982 ms total (1,268 ms acquire, 407 ms pgvector type registration, 142 ms query). Six subsequent warm requests had a 575 ms median total; warm adapter registration was about 0.02 ms, query/fetch about 406 ms median, and lease release about 0.05 ms. This is retrieval-only timing, not end-to-end `/api/recognize` or a webcam measurement.
- The warm measurement is approximately 55% below the earlier direct-connect/search median, but the cold-start cost remains. The pooled connection now registers pgvector types once per live connection, commits successful read-only lookups before release, and reports acquire/adapter/query/release timings. Server responses include processing phases for future browser measurements.
- The UI already prevents overlapping requests and suppresses repeated pose fingerprints. The reported 4,738.9 ms live API time was not reproduced in an authenticated webcam session, so no end-to-end latency improvement is claimed.

Most frequent **accepted** validation confusions were Tripathaka → Ardhapathaka (3), Shukatundam → Aralam (3), and single cases of Pathaka → Ardhapathaka, Hamsapaksha → Mrigasirsha, Mayura → Trishulam, Ardhapathaka → Trishulam, Trishulam → Mayura, and Tripathaka → Pathaka. These show the remaining visually similar-class limitations; no prediction was fabricated.

## Root-cause orientation experiment

Dataset preprocessing reads source images in their original orientation. The webcam UI mirrors its preview with CSS, but the capture helper also reflected the actual pixels sent to the backend. A synthetic horizontal reflection of validation landmark X coordinates (not a live-webcam test) reduced top-1 accuracy from **96.48% to 51.95%**, and 0.99 coverage from **91.80% to 26.00%**; accepted precision fell to **79.61%**. This strongly supports camera-frame mirroring as a major cause of asymmetric mudras becoming uncertain or confused. The capture now preserves source orientation while the preview remains mirrored.

Pathaka performed comparatively well on the unreflected validation split (98.36% raw top-1 and 1.64% rejection). Its broad, open-palm configuration is less sensitive to horizontal reflection than several directional/finger-contact shapes. The score is not evidence that every Pathaka prediction is correct.

## Remaining limitations

- The evaluation is static-image and image-level; real webcam lighting, distance, performer variation, and full interactive Learning/Free Practice behavior have not been tested.
- Wrist-centering and scale normalization preserve finger ordering, rotation and lateral orientation. There is no rotation or left/right canonicalization; pose variation and visually similar mudras remain confusable.
- Hamsapaksha, Simhamukham, Mrigasirsha, Alapadmam and Hamsasyam have the lowest validation recall/coverage in this run. More performer-grouped references and capture tests are needed before changing thresholds or the representation.
- The current vector model supports one hand only; the database catalogue currently marks all 28 entries as one-hand. Two-hand recognition is not implemented.
- Feedback is a statistical reference comparison with limited reliability, not teacher-validated guidance.
