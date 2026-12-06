# Recognition Test Results

## Evaluation protocol

The original dataset contains 16,120 images in 30 mapped folders for all 28
catalogue labels. All images decoded at 666×500; none contained EXIF performer
metadata. The processed table has 11,944 landmark rows; 4,176 source files have
no row, and their extraction skip reason was not recorded.

The previous random image-level split had no filename-key overlap but did have
content leakage: 680 exact-duplicate groups crossed split boundaries. A
heuristic pHash/SSIM screen found 972 multi-image components crossing the old
split partitions. Accordingly, previous random-split figures of 96.48% Top-1
and 99.27% accepted precision are **superseded and must not be used as
generalization estimates**.

For this report, exact hashes and near-duplicate edges (64-bit DCT pHash
Hamming distance ≤4 and global SSIM ≥0.985 on 64×64 grayscale) were joined
into content components. One 18-file Aralam/Shukatundam exact-label conflict
was excluded rather than relabelled. A deterministic `StratifiedGroupKFold`
split (seed 2026) produced 5,115 train, 1,098 validation and 1,099 test
representatives, with all classes present in each partition. This is
duplicate/content-disjoint, **not performer-independent**; the dataset has no
performer identifiers.

## Primary production-baseline test

The existing cosine nearest-reference method uses the maximum reference
similarity for each distinct mudra and accepts only when the top similarity is
at least 0.99. Similarity is a 0–1 cosine-derived score, not a calibrated
probability.

| Metric | Validation | Test |
|---|---:|---:|
| Samples | 1,098 | 1,099 |
| Raw Top-1 accuracy, before rejection | 91.35% | 91.54% |
| Top-3 accuracy | 97.63% | 96.09% |
| Macro precision | 90.93% | 91.04% |
| Macro recall | 90.81% | 90.60% |
| Macro-F1 | 90.69% | 90.74% |
| Coverage at 0.99 | 85.43% | 83.89% |
| Accepted precision at 0.99 | 97.12% | 97.29% |
| Rejection / uncertain rate | 14.57% | 16.11% |

Test confusion matrix (including `UNCERTAIN`):
[`recognition_test_confusion_matrix.csv`](../backend/dataset/analysis/recognition_test_confusion_matrix.csv).
Validation matrix:
[`recognition_validation_confusion_matrix.csv`](../backend/dataset/analysis/recognition_validation_confusion_matrix.csv).
Per-attempt test predictions and top-three classes:
[`recognition_test_predictions.csv`](../backend/dataset/analysis/recognition_test_predictions.csv).

## Per-mudra test results

Precision, recall and F1 apply the production 0.99 acceptance rule; uncertain
predictions are not counted as correct. Raw Top-1 is shown separately.

| Mudra | Test n | Raw Top-1 | Precision | Recall | F1 | Rejected |
|---|---:|---:|---:|---:|---:|---:|
| Alapadmam | 25 | 92.00% | 100.00% | 72.00% | 83.72% | 28.00% |
| Aralam | 44 | 86.36% | 94.74% | 81.82% | 87.80% | 15.91% |
| Ardhachandran | 37 | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% |
| Ardhapathaka | 27 | 59.26% | 72.73% | 59.26% | 65.31% | 11.11% |
| Bramaram | 27 | 96.30% | 100.00% | 70.37% | 82.61% | 29.63% |
| Chandrakala | 39 | 100.00% | 100.00% | 92.31% | 96.00% | 7.69% |
| Chaturam | 30 | 100.00% | 100.00% | 86.67% | 92.86% | 13.33% |
| Hamsapaksha | 17 | 76.47% | 83.33% | 58.82% | 68.97% | 41.18% |
| Hamsasyam | 46 | 89.13% | 97.14% | 73.91% | 83.95% | 26.09% |
| Kangulam | 36 | 94.44% | 100.00% | 88.89% | 94.12% | 11.11% |
| Kapith | 41 | 92.68% | 100.00% | 78.05% | 87.67% | 17.07% |
| Katakamukha | 93 | 92.47% | 97.30% | 77.42% | 86.23% | 22.58% |
| Katrimukha | 42 | 88.10% | 96.30% | 61.90% | 75.36% | 35.71% |
| Mayura | 40 | 85.00% | 100.00% | 82.50% | 90.41% | 17.50% |
| Mrigasirsha | 26 | 84.62% | 100.00% | 69.23% | 81.82% | 23.08% |
| Mukulam | 28 | 85.71% | 100.00% | 78.57% | 88.00% | 21.43% |
| Mushti | 32 | 96.88% | 100.00% | 78.12% | 87.72% | 21.88% |
| Padmakosha | 31 | 90.32% | 100.00% | 74.19% | 85.19% | 25.81% |
| Pathaka | 42 | 90.48% | 100.00% | 88.10% | 93.67% | 7.14% |
| Samdamsha | 87 | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% |
| Sarpasirsha | 34 | 97.06% | 93.94% | 91.18% | 92.54% | 5.88% |
| Shukatundam | 36 | 86.11% | 100.00% | 86.11% | 92.54% | 11.11% |
| Sikharam | 39 | 100.00% | 100.00% | 94.87% | 97.37% | 5.13% |
| Simhamukham | 43 | 88.37% | 100.00% | 74.42% | 85.33% | 23.26% |
| Suchi | 36 | 97.22% | 100.00% | 86.11% | 92.54% | 11.11% |
| Tamarachudam | 36 | 94.44% | 100.00% | 77.78% | 87.50% | 22.22% |
| Tripathaka | 37 | 83.78% | 77.50% | 83.78% | 80.52% | 5.41% |
| Trishulam | 48 | 89.58% | 100.00% | 77.08% | 87.06% | 20.83% |

CSV artifacts contain grouped train/validation/test class counts and the
unrounded metrics:
[`recognition_grouped_class_counts.csv`](../backend/dataset/analysis/recognition_grouped_class_counts.csv),
[`recognition_test_per_class_metrics.csv`](../backend/dataset/analysis/recognition_test_per_class_metrics.csv).

## Most frequent confusions

Among accepted but incorrect baseline predictions on test:

| Actual → predicted | Count |
|---|---:|
| Ardhapathaka → Tripathaka | 8 |
| Tripathaka → Ardhapathaka | 3 |
| Mrigasirsha → Hamsapaksha | 2 |
| Kapith → Katakamukha | 2 |

The Ardhapathaka/Tripathaka pair is the strongest observed confusion in this
split. Other single accepted errors are listed in the row-level predictions
and full confusion matrix.

## Classifier/feature comparison

The enriched RBF SVC adds ten joint angles and ten fingertip-to-fingertip
distances to the normalized 63 coordinates. The candidate selected by
validation achieved 94.54% test Top-1, 97.45% Top-3 and 94.16% macro-F1. It is
an offline experiment and was not integrated into production.

The full comparison, including validation-only rotation, mirror augmentation,
5-NN and SVC candidates, is in
[`recognition_model_comparison.csv`](../backend/dataset/analysis/recognition_model_comparison.csv).
The selected SVC's per-class metrics are in
[`recognition_svc_test_per_class_metrics.csv`](../backend/dataset/analysis/recognition_svc_test_per_class_metrics.csv)
and its raw test confusion matrix is in
[`recognition_svc_test_confusion_matrix.csv`](../backend/dataset/analysis/recognition_svc_test_confusion_matrix.csv).

The SVC output is not calibrated confidence. A separate validation-group
logistic calibration experiment selected a threshold for ≥99% validation
precision, but reached only 2.74% validation coverage and 4.55% test coverage
(100% precision among accepted test examples). This is inadequate coverage
for live practice:
[`recognition_calibrated_svc.csv`](../backend/dataset/analysis/recognition_calibrated_svc.csv).

## Threshold calibration and Hamsasyam

The 97.96% historic Hamsasyam score is 0.9796 in the existing 0–1 score unit.
The production decision is `similarity >= 0.99`; therefore it is correctly
rejected as `UNCERTAIN`. This is a threshold decision, not a claim that the
hand was absent. The exact historic top-three cannot be reproduced because
the candidate list and landmarks were not saved.

Cosine thresholds selected on validation to target accepted precision of 99%
and 99.5% were 0.996304 and 0.996786. On test they achieved 99.05% precision
at 66.97% coverage and 99.29% precision at 64.51% coverage, respectively.
They were not adopted; both reject substantially more examples than the
existing cutoff.
[`recognition_threshold_validation_calibration.csv`](../backend/dataset/analysis/recognition_threshold_validation_calibration.csv)
contains the full measurements.

## Top-two margin rejection experiment (not deployed)

As a diagnostic for high-scoring class confusions, a top-1/top-2 similarity
margin was selected on validation only. The 0.99 similarity cutoff was kept
fixed; a frame was accepted only if its top score met that cutoff and the
difference from its runner-up was at least `0.00486067`. This is a raw
similarity-score gap, not calibrated confidence.

| Policy | Validation accepted precision / coverage | Test accepted precision / coverage | Test rejection |
|---|---:|---:|---:|
| Production baseline: similarity ≥0.99 | 97.12% / 85.43% | 97.29% / 83.89% | 16.11% |
| Margin experiment: similarity ≥0.99 and top-two gap ≥0.00486067 | 99.04% / 75.59% | 99.51% / 74.25% | 25.75% |

The margin policy reduces accepted errors from 25 to 4 on the 1,099-example
test, but also rejects many correct Pathaka examples: Pathaka recall falls
from 88.10% (7.14% rejected) to 21.43% (78.57% rejected). Aralam recall
changes from 81.82% to 77.27%. It is therefore **not deployed**; the aggregate
precision gain does not justify this class-specific coverage loss, and the
runner-up score for the reported live frame is unavailable. The separate
validation/test predictions, per-class metrics and confusion matrices are in
[`recognition_margin_test_predictions.csv`](../backend/dataset/analysis/recognition_margin_test_predictions.csv),
[`recognition_margin_test_per_class_metrics.csv`](../backend/dataset/analysis/recognition_margin_test_per_class_metrics.csv),
[`recognition_margin_test_confusion_matrix.csv`](../backend/dataset/analysis/recognition_margin_test_confusion_matrix.csv),
and their validation counterparts.

## Latency, temporal behavior and live-test status

The earlier retrieval-only probe recorded approximately 1,982 ms on a cold
pooled lookup and 575 ms median over six warm lookups. A warm query scanned
8,360 pgvector references with no vector index. These are not end-to-end
recognition or webcam measurements. The reported 4,738.9 ms live API time was
not reproduced in an authenticated session.

Practice combines a local pose stability gate with backend temporal voting.
The default window is five webcam frames sampled at 200 ms intervals, with at
least three valid single-hand predictions and 80% class agreement. The existing
per-frame 0.99 threshold is unchanged. No-hand frames are excluded from voting;
uncertain predictions from valid landmarks remain in the agreement denominator.
The chosen similarity is taken from the representative frame and is not a
calibrated confidence. No live sequence or multi-condition webcam test was
available; neither a latency improvement nor real-world accuracy improvement
is claimed.

### Stabilization sequence fixture (not a webcam evaluation)

| Frame | Raw result | Similarity |
|---:|---|---:|
| 1 | Aralam | 99.10% |
| 2 | NO HAND DETECTED | — |
| 3 | Shukatundam | 99.07% |
| 4 | Aralam | 99.05% |
| 5 | Aralam | 99.11% |
| 6 | Aralam | 99.08% |

Five frames produced valid landmarks. Aralam received 4/5 votes (80%);
Shukatundam received 1/5. The stabilized prediction was Aralam, using frame 1
as its representative. This controlled service test verifies that no-hand
frames do not count and one conflicting high score cannot win by itself.
Separate deterministic tests cover Shukatundam consensus, unstable/insufficient
evidence, no-hand-only windows, and stabilizer handling for all 28 labels.
Synthetic labels test the consensus logic only; they do not measure each
mudra's classifier performance.

False-acceptance rate, population rejection rate, actual frames-to-acceptance
and end-to-end before/after latency remain **unmeasured** because no temporal
held-out sequences or authenticated live webcam session were available. Five
frames span four sampling intervals (about 0.8 seconds from first to last);
this is a configured capture span, not measured total response time. One
persisted record contains per-frame candidates, voting counts and the
representative frame index. The frontend suppresses overlapping calls and
pauses after the result until Continue; network retry idempotency remains
unverified.

## Automated verification

The evaluator is in `backend/evaluate_recognition_robustness.py` and writes
only analysis outputs; it does not overwrite source images or production
reference data. Focused tests cover perceptual grouping, group-disjoint
splitting, and engineered feature shape/finite values. Full-suite results are
recorded in `docs/TEST_RESULTS.md`.
