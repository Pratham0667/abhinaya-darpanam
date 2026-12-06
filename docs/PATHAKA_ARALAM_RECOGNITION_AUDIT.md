# Pathaka/Aralam Recognition Audit

## Finding

The reported Learning Mode result is a stable but incorrect classifier
prediction. Five-frame agreement establishes consistency, not semantic
correctness. Learning Mode did the right target comparison: it showed and
persisted Aralam as incorrect for a Pathaka target rather than forcing the
target to pass.

The exact webcam event cannot be reconstructed. Its landmarks, source frame,
attempt ID and top-three candidates were not supplied or persisted with that
historic result. In particular, the reported 99.10% top score does not reveal
the runner-up score, so it cannot establish whether a top-two margin would
have rejected it.

## Audit results

- All 30 dataset folders map to the 28 catalogue labels. In particular,
  `Pathaka(1)` maps to Pathaka, while `Aralam(1)` maps to Aralam.
- Processed row labels and mudra IDs agree with the folder/catalogue mapping.
  The prior vector audit compared 11,944 stored vectors with their source
  feature rows and found no ID, label or embedding mismatch.
- Dataset and live inference use MediaPipe's 21-point ordering and the same
  wrist-centred, scale-normalized 63-value representation. No Pathaka/Aralam
  preprocessing or camera-orientation mismatch was identified.
- One separate 18-file exact-duplicate group has conflicting Aralam and
  Shukatundam labels. It is excluded from grouped evaluation and was not
  changed; it does not contain Pathaka.
- Pathaka and Aralam have 406 and 505 valid processed vectors respectively.
  The content-disjoint test contains 42 Pathaka and 44 Aralam examples.
  Performer identifiers are unavailable, so these results are not
  performer-independent.

## Held-out Pathaka/Aralam results

The test split is duplicate/content-disjoint. The production recognizer ranks
all 28 classes by their best cosine similarity and accepts the top class at
the existing 0.99 cutoff.

| Actual class | Predicted Pathaka | Predicted Aralam | Other accepted class | UNCERTAIN | Total |
|---|---:|---:|---:|---:|---:|
| Pathaka | 37 | 0 | 2 (one Ardhapathaka, one Sarpasirsha) | 3 | 42 |
| Aralam | 0 | 36 | 1 (Hamsasyam) | 7 | 44 |

Thus, the full 28-class held-out test did **not** reproduce a Pathaka↔Aralam
confusion. It did show accepted high-score errors involving both classes:

| Image | Actual | Top 1 | Similarity | Top 2 | Similarity | Top 3 | Similarity |
|---|---|---|---:|---|---:|---|---:|
| `Pathaka_336.jpg` | Pathaka | Sarpasirsha | 0.99793214 | Pathaka | 0.99648986 | Tripathaka | 0.99478245 |
| `Pathaka_554.jpg` | Pathaka | Ardhapathaka | 0.99008112 | Pathaka | 0.98878168 | Shukatundam | 0.97211641 |
| `Aralam_260.jpg` | Aralam | Hamsasyam | 0.99029582 | Simhamukham | 0.98847967 | Shukatundam | 0.98558352 |

A separate **binary-only diagnostic** compares only Pathaka and Aralam
references, always selecting whichever of those two scores is larger. It is
not the production 28-class decision rule and applies no 0.99 rejection:

| Actual | Predicted Pathaka | Predicted Aralam |
|---|---:|---:|
| Pathaka | 42 | 0 |
| Aralam | 2 | 42 |

The two Aralam-to-Pathaka binary errors were `Aralam_220.jpg` (Pathaka
0.96707366, Aralam 0.95545282) and `Aralam_124.jpg` (Pathaka 0.98311329,
Aralam 0.98161931). Both scores are below the production acceptance cutoff.
This diagnostic indicates pairwise visual overlap, but does not explain the
reported webcam prediction.

The full 28-class per-mudra precision, recall and F1, confusion matrix, and
attempt-level candidates are recorded in
[`RECOGNITION_TEST_RESULTS.md`](./RECOGNITION_TEST_RESULTS.md) and the
[`recognition_test_predictions.csv`](../backend/dataset/analysis/recognition_test_predictions.csv)
artifact.

## Why a high score can be wrong

The system performs nearest-reference classification: it chooses the class
with the greatest cosine-derived similarity among stored references. The
0.99 rule rejects low scores, but does not calibrate the score as a
probability, establish class separation, or compare the winner against its
runner-up. A 99.10% similarity is therefore not a 99.10% probability of the
label being correct. Temporal voting can repeat the same ranking error across
five frames.

No evidence found a wrong Pathaka/Aralam data label or mismatched
preprocessing. The remaining plausible cause is a representation/class
overlap or live-camera domain difference, but the available static dataset
does not identify which caused this particular event.

## Margin experiment and deployment decision

An offline margin gate was selected using validation data only: keep the
existing 0.99 top-score cutoff, and additionally require a top-two score gap
of at least `0.00486067`. This is a score difference, not confidence.

| Policy | Validation accepted precision / coverage | Test accepted precision / coverage | Test rejected |
|---|---:|---:|---:|
| Existing 0.99 score cutoff | 97.12% / 85.43% | 97.29% / 83.89% | 16.11% |
| Margin candidate | 99.04% / 75.59% | 99.51% / 74.25% | 25.75% |

The candidate reduced accepted errors on test from 25 to 4, but Pathaka recall
dropped from 88.10% to 21.43%; 78.57% of Pathaka test attempts became
uncertain. Aralam recall also dropped from 81.82% to 77.27%. This is too large
a per-class coverage loss to ship as a global rule. It would have rejected the
high-scoring `Pathaka_336.jpg` error because its top-two gap is only 0.00144228,
but that does not prove it would reject the user's Aralam prediction.

**No production recognition logic or threshold was changed.** The margin
policy remains an offline experiment with separate artifacts:

- [`recognition_margin_test_confusion_matrix.csv`](../backend/dataset/analysis/recognition_margin_test_confusion_matrix.csv)
- [`recognition_margin_test_per_class_metrics.csv`](../backend/dataset/analysis/recognition_margin_test_per_class_metrics.csv)
- [`recognition_margin_test_predictions.csv`](../backend/dataset/analysis/recognition_margin_test_predictions.csv)
- Corresponding `recognition_margin_validation_*` files

No dataset labels, database vectors, historical practice records or sessions
were modified. Learning Mode continues to show the selected target and
classifier prediction separately and stores the real incorrect outcome.

## Changed files and verification

- `backend/evaluate_recognition_robustness.py` — added a separate offline
  margin experiment and emitted separate experiment artifacts; production
  baseline artifacts still use the original 0.99 rule.
- `backend/tests/test_recognition_robustness.py` — tests the offline margin
  acceptance calculation.
- `docs/RECOGNITION_TEST_RESULTS.md` — reports both baseline and margin
  experiment without conflating them.
- `docs/IMPLEMENTATION_CHANGELOG.md` — records audit and deployment decision.

Verification:

- Grouped held-out evaluator completed over 5,115 train, 1,098 validation and
  1,099 test representatives, with all 28 labels in each partition.
- Backend: `python -m pytest -v tests/` — 93 passed; 14 existing
  Matplotlib/PyParsing deprecation warnings.
- Frontend: `npm test` — 9 passed.
- Frontend: `npm run build` — passed.
- No authenticated live webcam session was run. The user's exact top-three,
  live latency and real-world performer-independent accuracy remain
  unverified. No claim is made that the reported Pathaka→Aralam webcam error
  is fixed.
