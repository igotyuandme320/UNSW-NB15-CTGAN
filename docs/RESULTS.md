# Member B: measured CTGAN experiment

**Quota status: complete.** The formal model completed all 50 epochs. Actual accepted synthetic rows: **3992**, requested: 3992, shortfall: **0**. Counts (accepted/requested): Analysis 1577/1577, Backdoor 1403/1403, Shellcode 904/904, Worms 108/108. The evaluated augmented set has **144166 rows**. All four requested quotas are complete, so CTGAN and SMOTENC now have the same augmentation counts. Generated classes were never reassigned and training rows were never copied to fill quotas.

## Sampling correction and provenance

Version 1 is superseded and preserved under `archive/v1/` and the immutable `member-c-handoff-v1` Release. CTGAN 0.12.1's named-condition helper indexed its zero-filled matrix-start array instead of its conditional-start array. On this fitted model the attack-class block starts at 161, while v1 activated positions in the protocol block. The training sampler used the correct conditional offsets, so its original 50-epoch fitted model was retained unchanged. Version 2 uses a small, tested generation-only adapter and regenerates all four classes with seed 42. It does not relabel outputs or alter fitted weights. Regression tests reproduce the upstream failure and verify the fix, including unchanged training conditions. See `results/conditioning_bug_reproduction.json`, `results/conditioning_audit.json` and `src/test_conditioning.py`.

After the offset correction, the initial 20,000-candidate Worms cap yielded 69 actual Worms records. Before the final sampling pass the minimum candidate cap was registered as 100,000 to complete the user's requested quotas. This change was based on actual generated label counts, not validation scores. The model, its seed, RF and quality rules were unchanged. `results/sampling_protocol_v2.json` records this continuation; diagnostic intermediate outputs are retained locally.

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
| CTGAN | 82.506327 | 66.071658 | 54.713320 | 56.715702 | 80.829679 | 2.137765 | 31.940328 |

Actual training sizes:

| method | training_rows | generated_rows | quota_status |
|---|---|---|---|
| Original | 140174 | 0 | not_applicable |
| Class Weight | 140174 | 0 | not_applicable |
| SMOTENC | 144166 | 3992 | complete |
| CTGAN | 144166 | 3992 | complete |

CTGAN minus each baseline, computed before rounding (percentage points):

| baseline | ctgan_macro_f1 | baseline_macro_f1 | macro_f1_delta_percentage_points | target_four_f1_delta_percentage_points |
|---|---|---|---|---|
| Original | 0.567157 | 0.556458 | 1.069890 | 2.760392 |
| Class Weight | 0.567157 | 0.573026 | -0.586867 | 2.198937 |
| SMOTENC | 0.567157 | 0.550203 | 1.695398 | 3.524224 |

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
| CTGAN | Analysis | 62.921348 | 13.238771 | 21.875000 | 56 | 423.000000 |
| CTGAN | Backdoor | 25.257732 | 14.285714 | 18.249534 | 49 | 343.000000 |
| CTGAN | Shellcode | 68.888889 | 67.685590 | 68.281938 | 155 | 229.000000 |
| CTGAN | Worms | 33.333333 | 13.636364 | 19.354839 | 3 | 22.000000 |

Per-class changes (percentage points):

| attack_cat | baseline | precision_delta_pp | recall_delta_pp | f1_delta_pp |
|---|---|---|---|---|
| Analysis | Original | 2.051783 | 0.000000 | 0.127427 |
| Analysis | Class Weight | 40.868116 | -0.472813 | 4.965379 |
| Analysis | SMOTENC | 38.611956 | -7.565012 | -0.545382 |
| Backdoor | Original | 1.757732 | 0.583090 | 0.938301 |
| Backdoor | Class Weight | 16.948694 | -18.950437 | 4.955074 |
| Backdoor | SMOTENC | 16.157090 | -10.495627 | 4.937083 |
| Shellcode | Original | 3.555556 | 3.493450 | 3.524229 |
| Shellcode | Class Weight | 7.124183 | 3.493450 | 5.326906 |
| Shellcode | SMOTENC | 11.555556 | -7.423581 | 3.253583 |
| Worms | Original | 11.111111 | 4.545455 | 6.451613 |
| Worms | Class Weight | -11.111111 | -4.545455 | -6.451613 |
| Worms | SMOTENC | 11.111111 | 4.545455 | 6.451613 |

## Sampling and quality

Actual conditional-label hit rates were Analysis 9.2778%, Backdoor 11.3143%, Shellcode 2.1091%, Worms 0.3688%. Among accepted records, 96.4930% had raw semantic-bound violations requiring repair. These remain substantial generator-quality limitations despite zero final nonfinite/illegal/integer violations. Distribution mismatches and substantial postprocessing limit sample representativeness. Metric changes are observations from one fixed run; quality checks do not establish the cause of a particular score change.

| attack_cat | quota | candidate_cap | candidates | label_hits | wrong_label_rejected | invalid_rejected | repaired_valid_candidates | valid_surplus_not_used | accepted | shortfall | seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Analysis | 1577 | 157700 | 18000 | 1670 | 16330 | 0 | 1599 | 93 | 1577 | 0 | 1.654318 |
| Backdoor | 1403 | 140300 | 14000 | 1584 | 12416 | 0 | 1535 | 181 | 1403 | 0 | 1.108951 |
| Shellcode | 904 | 100000 | 44000 | 928 | 43072 | 0 | 898 | 24 | 904 | 0 | 3.439237 |
| Worms | 108 | 100000 | 32000 | 118 | 31882 | 0 | 112 | 10 | 108 | 0 | 2.525561 |

Quality checks use the same rules for both methods and only 42 input columns for duplication/matching. The all-label-matched candidate stage includes records before any repair/rejection; the paired before/after stages correspond to the final accepted records. `synthetic_duplicate_rows_all` counts all members of within-class duplicate groups; `synthetic_duplicate_excess` counts the excess copies; the across-all-classes column additionally detects duplicates crossing class labels. Every raw candidate, including actual wrong-label outputs, is retained locally in `local/full/candidates_*.csv`; wrong labels are counted in `sampling.json` and excluded. SMOTENC's original exported samples were audited without changing A's baseline. Applying the same repairs to SMOTENC is an audit-only comparison, not a fourth rerun of A's RF.

| method | stage | attack_cat | rows | missing_cells | missing_rows | nonfinite_numeric_cells | nonfinite_numeric_rows | illegal_category_cells | illegal_category_rows | negative_packet_byte_cells | negative_packet_byte_rows | negative_numeric_rows | semantic_bounds_violation_cells | semantic_bounds_violation_rows | empirical_outside_training_range_cells | empirical_outside_training_range_rows | noninteger_cells | noninteger_rows | synthetic_duplicate_rows_all | synthetic_duplicate_excess | synthetic_duplicate_rows_across_all_classes | real_training_exact_matches | real_training_exact_match_fraction | derived_label_mismatch_rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CTGAN | all_label_matched_candidates_before_repair | Analysis | 1670 | 0 | 0 | 0 | 0 | 0 | 0 | 826 | 679 | 1599 | 8552 | 1599 | 8724 | 1607 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | all_label_matched_candidates_before_repair | Backdoor | 1584 | 0 | 0 | 0 | 0 | 0 | 0 | 668 | 546 | 1535 | 8043 | 1535 | 8187 | 1538 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | all_label_matched_candidates_before_repair | Shellcode | 928 | 0 | 0 | 0 | 0 | 0 | 0 | 148 | 135 | 898 | 3098 | 898 | 3251 | 905 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | all_label_matched_candidates_before_repair | Worms | 118 | 0 | 0 | 0 | 0 | 0 | 0 | 13 | 13 | 112 | 379 | 112 | 389 | 112 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | before_repair_paired_to_accepted | Analysis | 1577 | 0 | 0 | 0 | 0 | 0 | 0 | 784 | 647 | 1514 | 8091 | 1514 | 8258 | 1522 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | before_repair_paired_to_accepted | Backdoor | 1403 | 0 | 0 | 0 | 0 | 0 | 0 | 585 | 480 | 1360 | 7093 | 1360 | 7220 | 1363 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | before_repair_paired_to_accepted | Shellcode | 904 | 0 | 0 | 0 | 0 | 0 | 0 | 140 | 128 | 875 | 3002 | 875 | 3155 | 882 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | before_repair_paired_to_accepted | Worms | 108 | 0 | 0 | 0 | 0 | 0 | 0 | 11 | 11 | 103 | 348 | 103 | 358 | 103 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | after_repair_evaluated | Analysis | 1577 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 494 | 453 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | after_repair_evaluated | Backdoor | 1403 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 383 | 346 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | after_repair_evaluated | Shellcode | 904 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 221 | 206 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
| CTGAN | after_repair_evaluated | Worms | 108 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 13 | 13 | 0 | 0 | 0 | 0 | 0 | 0 | 0.000000 | 0 |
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
| sampling_seconds | 8.797777 |
| quality_seconds | 1.793120 |
| transform_seconds | 0.162302 |
| rf_training_seconds | 19.279318 |
| prediction_seconds | 0.048829 |

## Local row-level delivery

`local/DELIVERY_MANIFEST.csv` and `results/delivery_manifest.csv` list relative paths, bytes and SHA-256. They include the saved CTGAN and RF models, row predictions, candidate outputs, accepted synthetic CSV, augmented training CSV and full logs. These files are intentionally excluded from Git; `bash run.sh /path/to/GAN_NIDS_Member_A.zip` regenerates them. `results/input_manifest.json` lists extracted A sources. The archive remains untouched beside this directory.
