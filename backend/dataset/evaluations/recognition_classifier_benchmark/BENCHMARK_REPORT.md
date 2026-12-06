# Offline Mudra Classifier Benchmark

## Protocol

- All models use the same normalized 63-value MediaPipe landmark representation and the same 28 canonical labels.
- Partitions are the deterministic content-disjoint grouped split from `evaluate_recognition_robustness.py` (seed 2026): 5115 train, 1098 validation, 1099 test examples. Exact/perceptual content groups do not cross partitions.
- Existing `dataset/splits/*.csv` were inspected and are random image-level splits from `split_dataset.py`; the audit found duplicate leakage across image splits, so those files were not used.
- Validation is split into three group-disjoint roles (seed 2027): hyperparameter selection, probability calibration, and rejection-threshold selection. The test partition is used only for final reported metrics and inference timing.
- Training-data-only preprocessing: StandardScaler is fit only on training examples for RBF-SVM and MLP. Random Forest receives the same 63 inputs without scaling. Class weighting is balanced for SVM, balanced-subsample for Random Forest, and balanced training sample weights for MLP.
- Class selection uses validation macro-F1, then accuracy, then shorter fit time. The rejection policy chooses the greatest coverage meeting at least 95% validation accepted precision with at least 20 accepted validation examples.
- Model scores and calibrated probabilities are not guaranteed correctness. The baseline's cosine similarity is not a probability.

## Final test comparison

| Model | Selected settings | Accuracy | Macro-F1 | Top-3 | Test accepted precision | Test rejection | Inference ms/sample | Fit seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| nearest_reference_baseline | `{"method": "maximum cosine similarity per class"}` | 91.54% | 90.74% | 96.09% | 97.29% | 16.11% | 0.1085 | 0.00 |
| random_forest | `{"max_features": "sqrt", "min_samples_leaf": 1, "n_estimators": 300}` | 91.08% | 90.46% | 96.45% | 96.00% | 11.19% | 0.1515 | 2.32 |
| rbf_svm | `{"C": 100.0, "gamma": "scale"}` | 94.09% | 93.49% | 97.09% | 93.22% | 16.83% | 0.4631 | 0.84 |
| mlp | `{"alpha": 0.001, "hidden_layer_sizes": [128, 64, 32]}` | 92.27% | 91.61% | 97.09% | 94.94% | 6.46% | 0.0130 | 28.82 |

Accuracy and macro-F1 are for raw top-1 model predictions before rejection. Rejection metrics use calibrated confidence with a threshold selected on the separate validation threshold-tuning fold. The baseline uses the existing 0.99 cosine similarity cutoff.

## Per-class test recall

| Mudra | nearest_reference_baseline | random_forest | rbf_svm | mlp |
|---|---:|---:|---:|---:|
| Alapadmam | 92.00% | 92.00% | 96.00% | 88.00% |
| Aralam | 86.36% | 84.09% | 90.91% | 90.91% |
| Ardhachandran | 100.00% | 100.00% | 100.00% | 100.00% |
| Ardhapathaka | 59.26% | 70.37% | 77.78% | 81.48% |
| Bramaram | 96.30% | 81.48% | 100.00% | 88.89% |
| Chandrakala | 100.00% | 100.00% | 100.00% | 100.00% |
| Chaturam | 100.00% | 100.00% | 100.00% | 96.67% |
| Hamsapaksha | 76.47% | 70.59% | 76.47% | 76.47% |
| Hamsasyam | 89.13% | 86.96% | 91.30% | 84.78% |
| Kangulam | 94.44% | 97.22% | 100.00% | 97.22% |
| Kapith | 92.68% | 90.24% | 90.24% | 90.24% |
| Katakamukha | 92.47% | 93.55% | 94.62% | 89.25% |
| Katrimukha | 88.10% | 83.33% | 92.86% | 95.24% |
| Mayura | 85.00% | 90.00% | 87.50% | 92.50% |
| Mrigasirsha | 84.62% | 96.15% | 96.15% | 96.15% |
| Mukulam | 85.71% | 82.14% | 85.71% | 89.29% |
| Mushti | 96.88% | 90.62% | 96.88% | 96.88% |
| Padmakosha | 90.32% | 87.10% | 87.10% | 87.10% |
| Pathaka | 90.48% | 95.24% | 90.48% | 88.10% |
| Samdamsha | 100.00% | 100.00% | 100.00% | 100.00% |
| Sarpasirsha | 97.06% | 97.06% | 97.06% | 97.06% |
| Shukatundam | 86.11% | 77.78% | 86.11% | 77.78% |
| Sikharam | 100.00% | 100.00% | 100.00% | 100.00% |
| Simhamukham | 88.37% | 83.72% | 93.02% | 81.40% |
| Suchi | 97.22% | 100.00% | 100.00% | 94.44% |
| Tamarachudam | 94.44% | 94.44% | 97.22% | 94.44% |
| Tripathaka | 83.78% | 86.49% | 94.59% | 97.30% |
| Trishulam | 89.58% | 89.58% | 93.75% | 95.83% |

## Pathaka and Aralam

| Model | Pathaka test recall | Pathaka → Aralam | Aralam test recall | Aralam → Pathaka |
|---|---:|---:|---:|---:|
| nearest_reference_baseline | 90.48% | 0 | 86.36% | 0 |
| random_forest | 95.24% | 0 | 84.09% | 0 |
| rbf_svm | 90.48% | 0 | 90.91% | 0 |
| mlp | 88.10% | 1 | 90.91% | 0 |

The row-level file `pathaka_aralam_test_predictions.csv` lists the actual, raw prediction, calibrated prediction, confidence, and rejection outcome for every Pathaka and Aralam test sample.

## Difficult classes and common confusions

- **nearest_reference_baseline**, lowest raw test recall: Ardhapathaka (59.3%), Hamsapaksha (76.5%), Tripathaka (83.8%), Mrigasirsha (84.6%), Mayura (85.0%).
  Most frequent directed confusions: Ardhapathaka → Tripathaka (8), Katakamukha → Bramaram (3), Katrimukha → Trishulam (3), Mrigasirsha → Hamsapaksha (3), Tripathaka → Ardhapathaka (3).
- **random_forest**, lowest raw test recall: Ardhapathaka (70.4%), Hamsapaksha (70.6%), Shukatundam (77.8%), Bramaram (81.5%), Mukulam (82.1%).
  Most frequent directed confusions: Ardhapathaka → Tripathaka (5), Aralam → Hamsasyam (4), Shukatundam → Aralam (4), Tripathaka → Pathaka (3), Trishulam → Hamsasyam (3).
- **rbf_svm**, lowest raw test recall: Hamsapaksha (76.5%), Ardhapathaka (77.8%), Mukulam (85.7%), Shukatundam (86.1%), Padmakosha (87.1%).
  Most frequent directed confusions: Ardhapathaka → Tripathaka (4), Kapith → Katakamukha (3), Mayura → Ardhapathaka (3), Padmakosha → Alapadmam (3), Shukatundam → Aralam (2).
- **mlp**, lowest raw test recall: Hamsapaksha (76.5%), Shukatundam (77.8%), Simhamukham (81.4%), Ardhapathaka (81.5%), Hamsasyam (84.8%).
  Most frequent directed confusions: Hamsasyam → Trishulam (4), Ardhapathaka → Tripathaka (3), Padmakosha → Alapadmam (3), Kapith → Katakamukha (2), Kapith → Tamarachudam (2).

## Probability calibration

Sigmoid calibration is fitted using only the dedicated validation calibration fold. The rejection threshold is selected on a separate validation fold. Test calibration metrics below are reported only after both choices are frozen.

| Model | Confidence source | Calibration threshold | Test Brier (multiclass) | Test log loss | Test top-label ECE (10 bins) |
|---|---|---:|---:|---:|---:|
| nearest_reference_baseline | raw cosine similarity (not calibrated) | — | — | — | — |
| random_forest | validation-fitted sigmoid-calibrated class probabilities | 0.544120 | 0.15058 | 0.46200 | 0.11939 |
| rbf_svm | validation-fitted sigmoid-calibrated class probabilities | 0.398735 | 0.39971 | 0.96222 | 0.40565 |
| mlp | validation-fitted sigmoid-calibrated class probabilities | 0.793946 | 0.14199 | 0.46622 | 0.08220 |

## Confusion matrices and artifacts

Each model has a raw 28×28 confusion matrix and a rejection-aware matrix with an additional `UNCERTAIN` prediction column. Per-class metrics, predictions, validation search results, calibration measurements, model settings and the exact grouped split membership are saved beside this report.

- `model_comparison.csv`
- `per_class_metrics.csv` and `<model>_per_class.csv`
- `confusion_matrices/<model>_raw.csv` and `confusion_matrices/<model>_accepted.csv`
- `<model>_test_predictions.csv`
- `pathaka_aralam_summary.csv` and `pathaka_aralam_test_predictions.csv`
- `frequent_confusions.csv`, `calibration_metrics.csv`, `validation_model_search.csv`
- `grouped_split_manifest.csv` and `benchmark_summary.json`

## Recommendation

rbf_svm is the strongest candidate selected by validation macro-F1 and also exceeds the nearest-reference baseline on both test macro-F1 and accuracy. This supports a future shadow evaluation only; it is not production approval.

## Limitations

- The source dataset has no performer identifiers. Content-disjoint groups prevent exact/near-duplicate leakage, but do not establish performer-independent generalization.
- The 28-class test set is a static-image sample, not a live webcam or multi-condition evaluation. Lighting, camera angle, distance, hand size and performer diversity are not represented as verified strata.
- 4,176 source images have no processed landmark row; per-image extraction skip reasons were not saved.
- One 18-file exact-duplicate component contains Aralam/Shukatundam conflicting labels and was excluded by the existing grouped split procedure rather than relabeled.
- Timings are local CPU batch measurements from this machine and are not API or end-to-end webcam latency.
- No model is integrated into production. Database records, stored vectors, API behavior, recognition thresholds and frontend files are unchanged.

## Reproduction

From `backend` in PowerShell:

```powershell
$env:MUDRA_DATASET_DIR = '<path-to-Bharatanatyam-Mudra-Dataset>'
.\venv\Scripts\python.exe benchmark_recognition_models.py
```

Optional output override:

```powershell
.\venv\Scripts\python.exe benchmark_recognition_models.py --source-dir '<dataset-root>' --output-dir 'dataset\evaluations\recognition_classifier_benchmark'
```

The benchmark uses Python 3.11.5, scikit-learn 1.9.1, and NumPy 1.26.4. No new package was installed.
