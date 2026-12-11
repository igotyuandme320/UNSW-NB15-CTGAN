# Member B: measured CTGAN experiment

**Quota status: PARTIAL, fixed candidate caps reached.** The formal model completed all 50 epochs. Actual accepted synthetic rows: **3344**, requested: 3992, shortfall: **648**. Counts (accepted/requested): Analysis 1577/1577, Backdoor 1403/1403, Shellcode 346/904, Worms 18/108. The evaluated augmented set has **143518 rows**. No caps were raised, labels reassigned or training rows copied to fill missing quotas. Thus the requested equal-quota CTGAN/SMOTENC comparison was not fully achieved; reported scores evaluate the actual underfilled CTGAN augmentation and cannot establish a matched-augmentation-budget advantage.

## Fixed method (English)

We trained one joint CTGAN (0.12.1) from scratch for 50 epochs using all 140,174 original training rows, 42 raw input features and the discrete conditional column `attack_cat`. The binary `label` was excluded. `proto`, `service`, `state`, `attack_cat`, `is_ftp_login` and `is_sm_ips_ports` were modeled as discrete variables. The seed was 42, batch size 500 and pac 10. Other parameters are recorded in `results/environment.json` and `config/experiment.json`. The two-epoch, 1,000-row smoke run used a separate model and is not a reported full experiment. No validation or official-test rows were used to fit or select the generator, sampling rules or hyperparameters.

We accepted a generated record only when its actual `attack_cat` equaled the requested condition. We rejected nonfinite numeric values and unknown categorical values. We clipped numeric fields at zero, rounded count/integer fields, and enforced documented integer-width limits for TTL, TCP window and TCP sequence fields. Empirical training maxima were not selection thresholds. The observed FTP-login values 2 and 4 were retained. We derived `label` from the actual class, never overwrote `attack_cat`, and never copied training rows to fill quotas. Per-class candidate caps were fixed before sampling. The original training rows and grouped split were preserved.

We appended the accepted records to the original training data in its original order. We reused A's fitted StandardScaler/OneHotEncoder (194 output columns) and trained RandomForestClassifier with 100 trees, random_state=42, class_weight=None and n_jobs=-1, matching A's other RF defaults. Validation order was unchanged. Ten-class metrics and one-vs-rest macro FPR were recomputed from A's saved predictions and checked against its summaries, confusion matrices and comparison table. A's three baseline evaluations were preserved.

## Measured validation scores

All values below are percent; target-four F1 is an unweighted mean across Analysis, Backdoor, Shellcode and Worms. Source CSVs retain unrounded fractional scores.

| Method | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Macro FPR | Target Four Mean F1 |
|---|---|---|---|---|---|---|---|
| Original | 82.295902 | 63.959900 | 53.777385 | 55.645812 | 80.749256 | 2.160678 | 29.179935 |
| Class Weight | 79.278869 | 60.986078 | 57.890650 | 57.302570 | 80.716053 | 2.342464 | 29.741391 |
| SMOTENC | 81.257998 | 58.534215 | 55.931310 | 55.020304 | 80.399705 | 2.228829 | 28.416104 |
| CTGAN | 82.469360 | 63.708860 | 54.212296 | 55.929378 | 80.994712 | 2.134701 | 29.347267 |

Actual training sizes (the CTGAN augmentation amount differs from SMOTENC):

| method | training_rows | generated_rows | quota_status |
|---|---|---|---|
| Original | 140174 | 0 | not_applicable |
| Class Weight | 140174 | 0 | not_applicable |
| SMOTENC | 144166 | 3992 | complete |
| CTGAN | 143518 | 3344 | partial_cap_reached |

CTGAN minus each baseline, computed before rounding (percentage points):

| baseline | ctgan_macro_f1 | baseline_macro_f1 | macro_f1_delta_percentage_points | target_four_f1_delta_percentage_points |
|---|---|---|---|---|
| Original | 0.559294 | 0.556458 | 0.283566 | 0.167331 |
| Class Weight | 0.559294 | 0.573026 | -1.373191 | -0.394125 |
| SMOTENC | 0.559294 | 0.550203 | 0.909074 | 0.931163 |

## Target classes

Precision, recall and F1 below are percent. Hits are confusion-matrix diagonal counts; Worms support is 22, so read its hits as hits/22.

| method | attack_cat | precision | recall | f1-score | hits | support |
|---|---|---|---|---|---|---|
| Original | Analysis | 60.869565 | 13.238771 | 21.747573 | 56 | 423.000000 |
| Original | Backdoor | 23.500000 | 13.702624 | 17.311234 | 47 | 343.000000 |
| Original | Shellcode | 65.333333 | 64.192140 | 64.757709 | 147 | 229.000000 |
| Original | Worms | 22.222222 | 9.090909 | 12.903226 | 2 | 22.000000 |
| Class Weight | Analysis | 22.053232 | 13.711584 | 16.909621 | 58 | 423.000000 |
| Class Weight | Backdoor | 8.309038 | 33.236152 | 13.294461 | 114 | 343.000000 |
| Class Weight | Shellcode | 61.764706 | 64.192140 | 62.955032 | 147 | 229.000000 |
| Class Weight | Worms | 44.444444 | 18.181818 | 25.806452 | 4 | 22.000000 |
| SMOTENC | Analysis | 24.309392 | 20.803783 | 22.420382 | 88 | 423.000000 |
| SMOTENC | Backdoor | 9.100642 | 24.781341 | 13.312451 | 85 | 343.000000 |
| SMOTENC | Shellcode | 57.333333 | 75.109170 | 65.028355 | 172 | 229.000000 |
| SMOTENC | Worms | 22.222222 | 9.090909 | 12.903226 | 2 | 22.000000 |
| CTGAN | Analysis | 59.375000 | 13.475177 | 21.965318 | 57 | 423.000000 |
| CTGAN | Backdoor | 20.524017 | 13.702624 | 16.433566 | 47 | 343.000000 |
| CTGAN | Shellcode | 65.800866 | 66.375546 | 66.086957 | 152 | 229.000000 |
| CTGAN | Worms | 22.222222 | 9.090909 | 12.903226 | 2 | 22.000000 |

Per-class changes (percentage points):

| attack_cat | baseline | precision_delta_pp | recall_delta_pp | f1_delta_pp |
|---|---|---|---|---|
| Analysis | Original | -1.494565 | 0.236407 | 0.217745 |
| Analysis | Class Weight | 37.321768 | -0.236407 | 5.055697 |
| Analysis | SMOTENC | 35.065608 | -7.328605 | -0.455064 |
| Backdoor | Original | -2.975983 | 0.000000 | -0.877667 |
| Backdoor | Class Weight | 12.214980 | -19.533528 | 3.139106 |
| Backdoor | SMOTENC | 11.423375 | -11.078717 | 3.121115 |
| Shellcode | Original | 0.467532 | 2.183406 | 1.329247 |
| Shellcode | Class Weight | 4.036160 | 2.183406 | 3.131924 |
| Shellcode | SMOTENC | 8.467532 | -8.733624 | 1.058601 |
| Worms | Original | 0.000000 | 0.000000 | 0.000000 |
| Worms | Class Weight | -22.222222 | -9.090909 | -12.903226 |
| Worms | SMOTENC | 0.000000 | 0.000000 | 0.000000 |

## Sampling and quality

Actual conditional-label hit rates were Analysis 1.2659%, Backdoor 1.5620%, Shellcode 0.3827%, Worms 0.0900%. Among accepted records, 96.7703% had raw semantic-bound violations requiring repair. These are substantial generator-quality limitations despite zero final nonfinite/illegal/integer violations. Low conditional fidelity caused the Shellcode/Worms shortfalls. Distribution mismatches and substantial postprocessing limit how much the extra rows can represent their intended classes. The small target-four F1 change is an observation from this one run, not evidence that these quality issues caused a particular score change.

| attack_cat | quota | candidate_cap | candidates | label_hits | wrong_label_rejected | invalid_rejected | repaired_valid_candidates | valid_surplus_not_used | accepted | shortfall | seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Analysis | 1577 | 157700 | 126000 | 1595 | 124405 | 0 | 1530 | 18 | 1577 | 0 | 10.600002 |
| Backdoor | 1403 | 140300 | 92000 | 1437 | 90563 | 0 | 1402 | 34 | 1403 | 0 | 7.710279 |
| Shellcode | 904 | 90400 | 90400 | 346 | 90054 | 0 | 337 | 0 | 346 | 558 | 7.654640 |
| Worms | 108 | 20000 | 20000 | 18 | 19982 | 0 | 17 | 0 | 18 | 90 | 1.730533 |

Quality checks use the same rules for both methods and only 42 input columns for duplication/matching. The all-label-matched candidate stage includes records before any repair/rejection; the paired before/after stages correspond to the final accepted records. `synthetic_duplicate_rows_all` counts all members of within-class duplicate groups; `synthetic_duplicate_excess` counts the excess copies; the across-all-classes column additionally detects duplicates crossing class labels. Every raw candidate, including actual wrong-label outputs, is retained locally in `local/full/candidates_*.csv`; wrong labels are counted in `sampling.json` and excluded. SMOTENC's original exported samples were audited without changing A's baseline. Applying the same repairs to SMOTENC is an audit-only comparison, not a fourth rerun of A's RF.

| method | stage | attack_cat | rows | missing_cells | missing_rows | nonfinite_numeric_cells | nonfinite_numeric_rows | illegal_category_cells | illegal_category_rows | negative_packet_byte_cells | negative_packet_byte_rows | negative_numeric_rows | semantic_bounds_violation_cells | semantic_bounds_violation_rows | empirical_outside_training_range_cells | empirical_outside_training_range_rows | noninteger_cells | noninteger_rows | synthetic_duplicate_rows_all | synthetic_duplicate_excess | synthetic_duplicate_rows_across_all_classes | real_training_exact_matches | real_training_exact_match_fraction | derived_label_mismatch_rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CTGAN | all_label_matched_candidates_before_repair | Analysis | 1595 | 0 | 0 | 0 | 0 | 0 | 0 | 582 | 512 | 1530 | 7548 | 1530 | 7685 | 1537 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | all_label_matched_candidates_before_repair | Backdoor | 1437 | 0 | 0 | 0 | 0 | 0 | 0 | 442 | 375 | 1402 | 6983 | 1402 | 7136 | 1406 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | all_label_matched_candidates_before_repair | Shellcode | 346 | 0 | 0 | 0 | 0 | 0 | 0 | 64 | 56 | 337 | 1082 | 337 | 1139 | 338 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | all_label_matched_candidates_before_repair | Worms | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 3 | 17 | 51 | 17 | 54 | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | before_repair_paired_to_accepted | Analysis | 1577 | 0 | 0 | 0 | 0 | 0 | 0 | 576 | 507 | 1513 | 7470 | 1513 | 7605 | 1520 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | before_repair_paired_to_accepted | Backdoor | 1403 | 0 | 0 | 0 | 0 | 0 | 0 | 429 | 363 | 1369 | 6808 | 1369 | 6958 | 1373 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | before_repair_paired_to_accepted | Shellcode | 346 | 0 | 0 | 0 | 0 | 0 | 0 | 64 | 56 | 337 | 1082 | 337 | 1139 | 338 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | before_repair_paired_to_accepted | Worms | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 3 | 17 | 51 | 17 | 54 | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | after_repair_evaluated | Analysis | 1577 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 415 | 390 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | after_repair_evaluated | Backdoor | 1403 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 323 | 293 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | after_repair_evaluated | Shellcode | 346 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 84 | 76 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | after_repair_evaluated | Worms | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| SMOTENC | original_evaluated_by_A | Analysis | 1577 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6523 | 1112 | 260 | 188 | 273 | 0 | 0.000000 | 0 |
| SMOTENC | original_evaluated_by_A | Backdoor | 1403 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4957 | 1062 | 151 | 110 | 166 | 0 | 0.000000 | 0 |
| SMOTENC | original_evaluated_by_A | Shellcode | 904 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4490 | 880 | 10 | 5 | 10 | 0 | 0.000000 | 0 |
| SMOTENC | original_evaluated_by_A | Worms | 108 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 752 | 106 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| SMOTENC | audit_only_same_repairs_not_evaluated | Analysis | 1577 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 514 | 365 | 599 | 0 | 0.000000 | 0 |
| SMOTENC | audit_only_same_repairs_not_evaluated | Backdoor | 1403 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 392 | 270 | 471 | 0 | 0.000000 | 0 |
| SMOTENC | audit_only_same_repairs_not_evaluated | Shellcode | 904 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 18 | 10 | 18 | 0 | 0.000000 | 0 |
| SMOTENC | audit_only_same_repairs_not_evaluated | Worms | 108 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 1 | 2 | 0 | 0.000000 | 0 |

See `results/quality_quantiles.csv` for within-class packet/byte quantiles and `results/quality_frequencies.csv` for protocol/service/state frequencies, including raw and repaired outputs. Validity and nonduplication do not establish realistic joint network behavior.

## Split integrity and limitations

Both input CSV hashes equal the supplied originals. The exact 42-feature train/validation intersection is 0 rows. Training has 59345 duplicate-feature excess rows, 1400 feature-identical groups with conflicting attack labels (24141 rows); validation has 372 such groups (6387 rows). Group-internal repeats and label conflicts were retained. Different labels attached to identical inputs cannot be resolved by a deterministic feature-only classifier; no conflict cleaning was added.

Results use one seed and one fixed configuration, without uncertainty estimates or hyperparameter search. Postprocessing changes generated distributions; both before/after audits are reported. A condition request is not guaranteed to produce that label, hence actual-label filtering and candidate accounting. No official test version was extracted or evaluated. Device kernels may vary across PyTorch/hardware despite seeding, so reruns may differ numerically. Baseline timing values belong to A's original environment; B's measured stage times are below.

## Runtime and environment

Python 3.12.10, PyTorch 2.8.0, device `mps`, 8 CPU threads. Package lock and actual constructor/RF parameters are included.

| stage | seconds |
|---|---|
| gan_training_seconds | 1009.681863 |
| sampling_seconds | 27.776049 |
| quality_seconds | 2.163314 |
| transform_seconds | 0.162454 |
| rf_training_seconds | 18.834289 |
| prediction_seconds | 0.046676 |

## Local row-level delivery

`local/DELIVERY_MANIFEST.csv` and `results/delivery_manifest.csv` list relative paths, bytes and SHA-256. They include the saved CTGAN and RF models, row predictions, candidate outputs, accepted synthetic CSV, augmented training CSV and full logs. These files are intentionally excluded from Git; `bash run.sh /path/to/GAN_NIDS_Member_A.zip` regenerates them. `results/input_manifest.json` lists extracted A sources. The archive remains untouched beside this directory.
