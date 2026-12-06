# Recognition Improvement Report

## Decision

No production classifier, similarity threshold, persisted record or database
vector was changed in this audit. The existing webcam orientation correction
and stable-pose/request guards remain in place.

An offline supervised candidate improved raw content-disjoint image-test
results, but its confidence/rejection policy was not adequate for safe live
acceptance. The app therefore continues using its established cosine
nearest-reference recognizer and 0.99 similarity cutoff. This is a deliberate
non-deployment decision, not a claim that the current recognizer is sufficient.

## What was compared

All methods used the same duplicate-component split (5,115 train, 1,098
validation, 1,099 test; seed 2026). Train/validation/test groups are disjoint
under exact and heuristic perceptual content grouping. The validation set
selected hyperparameters/features; test metrics were calculated after
selection.

The existing representation is normalized wrist-centred 21×3 landmarks
(63 values). Additional offline experiments were:

- palm-axis rotation-normalized cosine nearest-reference;
- horizontal-mirror reference augmentation;
- 5-nearest-neighbour cosine;
- standardized RBF SVC with raw coordinates, C=1 and C=10;
- class-balanced standardized RBF SVC, C=10;
- standardized RBF SVC using raw coordinates plus ten internal finger-joint
  angles and ten pairwise fingertip distances, C=10.

| Candidate | Validation Top-1 | Validation Top-3 | Validation macro-F1 | Test Top-1 | Test Top-3 | Test macro-F1 |
|---|---:|---:|---:|---:|---:|---:|
| Cosine nearest reference, production cutoff 0.99 | 91.35% | 97.63% | 90.69% | 91.54% | 96.09% | 90.74% |
| Palm-axis rotation cosine | 90.07% | 96.27% | 89.15% | — | — | — |
| Mirror-augmented cosine | 90.89% | 97.54% | 90.19% | — | — | — |
| 5-NN cosine | 90.44% | — | 89.67% | — | — | — |
| Raw-coordinate RBF SVC, C=1 | 88.16% | 96.81% | 87.48% | — | — | — |
| Raw-coordinate RBF SVC, C=10 | 94.26% | 98.45% | 93.66% | — | — | — |
| Class-balanced raw RBF SVC, C=10 | 93.90% | 98.54% | 93.19% | — | — | — |
| Coordinates + joint angles + fingertip distances RBF SVC, C=10 | 94.63% | 98.72% | 94.12% | **94.54%** | **97.45%** | **94.16%** |

The selected SVC candidate gained 3.00 percentage points in raw Top-1 and
3.42 points in macro-F1 over the cosine baseline on this test. These are
static-image, content-disjoint results only. They are not unseen-performer or
webcam results. The expanded feature representation has not been integrated
into the live endpoint or persisted as a deployable artifact.

## Rejection and confidence experiment

Cosine similarity threshold tuning used validation predictions only:

| Validation target precision | Chosen cosine cutoff | Validation precision / coverage | Test precision / coverage | Test rejection |
|---|---:|---:|---:|---:|
| ≥99.00% | 0.996304 | 99.00% / 63.93% | 99.05% / 66.97% | 33.03% |
| ≥99.50% | 0.996786 | 99.55% / 60.66% | 99.29% / 64.51% | 35.49% |

The cutoff was not changed: the improved accepted precision requires rejecting
about one third of test examples, a large coverage cost, and the test domain is
not performer-independent.

The enriched SVC's raw score is not a calibrated probability. A separate
group-disjoint experiment selected the SVC on a train holdout, fit a logistic
calibration layer on one validation group partition and selected the
confidence threshold on a separate validation partition. Its 99% validation
precision target yielded 2.74% validation coverage. On test it reached 100%
precision among accepted predictions but only 4.55% coverage (95.45% rejected).
That policy is not useful for live practice and does not justify deployment.

Consequently, neither a lower cosine threshold nor a new per-class threshold
was adopted. Similarity remains labeled as similarity, not confidence or
accuracy.

## Live webcam changes and non-changes

- Training and webcam extraction share MediaPipe Solutions landmarks, point
  order and the same normalization.
- Webcam image capture preserves source orientation while the preview is
  mirrored. The earlier capture reflection mismatch was fixed before this
  audit; no new orientation behavior was introduced here.
- Practice already waits for four stable frames, prevents overlapping requests
  and suppresses repeated pose fingerprints.
- The browser does not aggregate multiple backend predictions over time.
  Adding multi-frame voting without captured live sequences would increase
  latency and could conceal persistent errors; it was not implemented.
- No authenticated live Practice run, physical camera condition matrix or
  before/after end-to-end latency test was available. No live performance
  improvement is claimed.

## Persistence, safety and artifact handling

- No model artifact was deployed and no production threshold was modified.
- No database migration or database update was run for this recognition audit.
- No source dataset file or existing database record was deleted or altered.
- Analysis outputs are reproducible CSV/JSON artifacts under
  `backend/dataset/analysis/`. The command and split seed are recorded in the
  audit JSON and test-results report.
- The 18 exact duplicate images labeled as both Aralam and Shukatundam remain
  untouched and are excluded from the new evaluation pending domain review.

## Remaining work before a production classifier change

1. Collect performer/session identifiers and record a performer-independent
   test set; include multiple camera angles, distances and lighting conditions.
2. Collect live sequences with ground-truth mudra labels and measure API and
   user-visible latency.
3. Revisit calibrated confidence on a larger disjoint calibration set; require
   a useful coverage/precision tradeoff, not only raw Top-1 improvement.
4. If that evidence supports the SVC, add versioned training/inference
   artifacts, model-loading failure behavior and backend integration tests
   before switching production traffic.
5. Preserve the current recognizer as rollback until live shadow evaluation
   confirms the replacement.
