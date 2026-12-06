# Recognition Audit

## Status and scope

This audit examines the 28-class single-hand recognizer, its dataset mappings,
feature generation, similarity/rejection rule, duplicate leakage, candidate
classifiers and the available latency measurements. It uses the original
dataset at `C:\Users\LENONO\OneDrive\Desktop\seeingpics\Bharatanatyam-Mudra-Dataset`
and the processed landmark table in `backend/dataset/processed_landmarks/`.
No source images, processed rows, database records or production thresholds
were changed.

The previous image-level random-split metrics in `docs/TEST_RESULTS.md` and
`docs/PROJECT_COMPLETION_AND_INTEGRATION_REPORT.md` are **superseded for
generalization claims**. Exact copies and perceptual near-duplicates crossed
those splits. Their figures remain in the documents as historical results,
not reliable held-out estimates.

## Catalogue and folder mapping

The application catalogue contains all 28 supported single-hand mudras. The
dataset has 30 folders, all mapped by `FOLDER_LABELS` in
`backend/dataset/scripts/process_dataset.py`:

| Dataset folder(s) | Catalogue label |
|---|---|
| `Alapadmam(1)` | Alapadmam |
| `Aralam(1)` | Aralam |
| `Ardhachandran(1)` | Ardhachandran |
| `Ardhapathaka(1)` | Ardhapathaka |
| `Bramaram(1)` | Bramaram |
| `Chandrakala(1)` | Chandrakala |
| `Chaturam(1)` | Chaturam |
| `Hamsapaksha(1)` | Hamsapaksha |
| `Hamsasyam(1)` | Hamsasyam |
| `Kangulam(1)` | Kangulam |
| `Kapith(1)` | Kapith |
| `kapitha_2`, `Katakamukha_1`, `Katakamukha_2` | Katakamukha |
| `Katrimukha(1)` | Katrimukha |
| `Mayura(1)` | Mayura |
| `Mrigasirsha(1)` | Mrigasirsha |
| `Mukulam(1)` | Mukulam |
| `Mushti(1)` | Mushti |
| `Padmakosha(1)` | Padmakosha |
| `Pathaka(1)` | Pathaka |
| `Samdamsha` source folder `Shanka(1)` | Samdamsha |
| `Sarpasirsha(1)` | Sarpasirsha |
| `Shukatundam(1)` | Shukatundam |
| `Sikharam(1)` | Sikharam |
| `Simhamukham(1)` | Simhamukham |
| `Suchi(1)` | Suchi |
| `Tamarachudam(1)` | Tamarachudam |
| `Tripathaka(1)` | Tripathaka |
| `Trishulam(1)` | Trishulam |

Folder labels were checked against the catalogue mapping when loading each
processed landmark row. No unmapped or mismatched label was found. The
`Shanka(1)` to Samdamsha mapping is intentional and matches the current
catalogue naming.

## Dataset integrity and usable references

- 16,120 source image files were inspected; all decoded, all were 666×500, and
  none had EXIF metadata. No performer identifier is available.
- The landmark table contains 11,944 valid feature rows for 8,941 exact
  content hashes. There are 1,079 repeated exact-content groups containing
  3,003 extra landmark rows.
- Across source images, there are 1,309 exact-duplicate groups and 3,535 extra
  file copies. 680 exact-duplicate groups crossed the old train/validation/
  test split boundaries.
- Perceptual screening used 64-bit DCT pHash (Hamming distance ≤4) plus global
  SSIM ≥0.985 on 64×64 grayscale images. It found 2,909 near-duplicate edges
  and 766 multi-image components; 972 components intersected old split
  partitions. These are heuristic content groups, not performer groups.
- One exact-content group contains 18 files carrying both Aralam and
  Shukatundam labels. It was excluded from the new evaluation rather than
  arbitrarily relabelled. The source labels remain unchanged.
- 4,176 source images have no processed feature row. Per-image extraction skip
  reasons were not persisted, so the audit cannot attribute those absences to
  unreadable images, no-hand detection, normalization failure or another
  specific cause.
- Every class has usable train, validation and test examples in the new
  duplicate-grouped split. The grouped counts, alongside raw valid-vector
  counts, are in
  [`recognition_grouped_class_counts.csv`](../backend/dataset/analysis/recognition_grouped_class_counts.csv).

The reproducible grouped split has 5,115 train, 1,098 validation and 1,099 test
representatives (seed 2026). It holds connected exact/perceptual content
components together. The test set was not used to select the classifier,
similarity threshold or feature variant.

## Pipeline audit

1. Dataset and live hand extraction use MediaPipe Solutions 21-point hand
   landmarks in the same point ordering.
2. Both feed the same wrist-centred, maximum-radius-scaled 63-value
   normalization. The model preserves lateral hand orientation and palm
   rotation; it has no left/right or in-plane rotation canonicalization.
3. Webcam capture now preserves source pixel orientation. The CSS preview is
   mirrored for user familiarity, but the submitted frame is not reflected.
   The earlier capture reflection mismatch was a material source of
   mismatched landmarks; a synthetic mirrored validation experiment previously
   caused a large accuracy/coverage collapse. That synthetic result is not a
   live-camera metric.
4. Production recognition uses nearest-reference cosine similarity per
   distinct mudra. It accepts a result only when its top class similarity is
   at least `0.99`; otherwise it rejects it as `UNCERTAIN`. A high similarity
   is not a calibrated probability.
5. The reported Hamsasyam score `0.9796` is 97.96%, below the 0.99 (99%)
   acceptance rule. The exact nearest three candidates for the historic
   webcam event cannot be recovered: its result did not persist the candidate
   list or landmarks, and no attempt identifier was supplied. The new grouped
   test is a separate evaluation, not a reconstruction of that event.

## Evaluation summary

On the grouped 1,099-sample test, the production cosine method had 91.54% raw
Top-1, 96.09% Top-3 and 90.74% macro-F1. At the unchanged 0.99 cutoff it
accepted 83.89%, rejected 16.11%, and had 97.29% precision among accepted
predictions.

Hamsasyam had 46 test examples: raw Top-1 89.13%, accepted precision 97.14%,
recall 73.91%, F1 83.95%, and rejection 26.09%. Pathaka had 42 examples:
raw Top-1 90.48%, accepted precision 100.00%, recall 88.10%, F1 93.67%, and
rejection 7.14%. These results show that Pathaka is not the only well-covered
class, and the new test does not support a universal explanation that it
always outperforms the other mudras. Its broad open-palm/finger-alignment
shape may be less sensitive to small fingertip-contact or angle variations
than poses such as Hamsasyam; that is a plausible geometric explanation, not a
causal finding from this dataset.

The most frequent accepted wrong pairs were Ardhapathaka → Tripathaka (8),
Tripathaka → Ardhapathaka (3), Mrigasirsha → Hamsapaksha (2), and Kapith →
Katakamukha (2). The explicit `UNCERTAIN` column is included in the baseline
confusion matrix. Full baseline and candidate per-class metrics and confusion
matrices are linked from `docs/RECOGNITION_TEST_RESULTS.md`.

## Latency and live behavior

Prior retrieval-only timing measured approximately 1,982 ms for one cold
pooled lookup and 575 ms median for six warm lookups. The warm pgvector query
scanned 8,360 references without a vector index; those figures are not
end-to-end API timings. The reported 4,738.9 ms live recognition request was
not reproduced in an authenticated webcam session.

The existing client requires four stable pose frames, allows one recognition
request at a time and suppresses duplicate pose fingerprints. It does not
perform temporal voting over multiple backend mudra predictions. No multi-frame
webcam recording was available to validate such voting, so it was not added.

## Findings and limitations

- The 0.99 global cutoff is a direct, measurable reason a 97.96% Hamsasyam
  similarity is rejected. On duplicate-grouped data, the same cutoff rejects
  26.09% of Hamsasyam samples and 16.11% overall.
- The earlier random image split overstated expected generalization because
  exact and near-duplicate content crossed its boundaries.
- The dataset has no performer metadata. The new split is content-disjoint,
  **not performer-independent**. No result here establishes accuracy on unseen
  performers, cameras, lighting or sessions.
- Joint-angle/distance features improved the measured raw SVC candidate, but
  its separately calibrated confidence policy had only 4.55% test coverage.
  It is not safe to substitute this candidate as a production recognizer.
- Current evidence supports more performer-grouped capture data and
  confidence calibration before deployment changes. It does not support
  lowering the threshold or claiming live recognition accuracy.
