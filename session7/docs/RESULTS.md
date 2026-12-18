# Session 7 measured results

Protocol: one GAN seed for each representation; three paired downstream RF seeds. Standard deviations are population SD across RF seeds, not GAN variability, confidence intervals or statistical significance. All methods were fixed before held-out reads. Session 6 validation had previously been inspected; test-no-overlap was not used for selection.

## validation (%)

| Method | Macro-F1 mean ± SD | Target-four F1 mean ± SD | Accuracy |
|---|---:|---:|---:|
| Original | 55.5289 ± 0.2478 | 29.0448 ± 0.5881 | 82.3367 |
| Class Weight | 56.3077 ± 0.8037 | 27.3829 ± 1.9341 | 79.1045 |
| SMOTENC | 55.1192 ± 0.1019 | 28.5147 ± 0.3033 | 81.2324 |
| CTGAN v2 | 55.9147 ± 0.5910 | 29.7928 ± 1.5325 | 82.4324 |
| Raw random5 | 55.7146 ± 0.2650 | 28.9965 ± 0.5815 | 82.4675 |
| Raw IF5 | 55.2150 ± 0.8444 | 28.0240 ± 1.7497 | 82.4115 |
| Log random5 | 55.7779 ± 0.0546 | 29.3192 ± 0.0886 | 82.3983 |
| Log IF5 | 55.6196 ± 0.4338 | 29.2597 ± 0.6367 | 82.4343 |

## test_no_overlap (%)

| Method | Macro-F1 mean ± SD | Target-four F1 mean ± SD | Accuracy |
|---|---:|---:|---:|
| Original | 48.1486 ± 0.6319 | 18.2430 ± 1.4980 | 78.9929 |
| Class Weight | 51.3929 ± 1.0645 | 23.9078 ± 2.7244 | 78.6297 |
| SMOTENC | 49.8426 ± 0.0873 | 22.0567 ± 0.2761 | 78.2403 |
| CTGAN v2 | 48.2731 ± 0.5627 | 18.1143 ± 1.1793 | 78.8601 |
| Raw random5 | 48.6241 ± 0.2975 | 19.0013 ± 0.6794 | 78.9807 |
| Raw IF5 | 48.5529 ± 0.1752 | 18.7228 ± 0.5441 | 78.9387 |
| Log random5 | 49.9803 ± 0.3787 | 22.3653 ± 1.0027 | 78.7269 |
| Log IF5 | 49.2284 ± 0.5340 | 20.5633 ± 1.2350 | 78.7413 |

## Interpretation boundaries

Log IF5 was the predeclared combined improvement, not selected as the best held-out result. Compare Raw IF5 versus Raw random5 and Log IF5 versus Log random5 to isolate ranking conditional on each fitted generator. Compare Log random5 versus Raw random5 for representation under random pool selection. CTGAN v2 versus Raw random5 also changes pool construction/deduplication, so that comparison cannot isolate ranking.

A higher IF score is guaranteed by ranking and is not independent quality validation. Inspect categorical TV/entropy, packet/byte quantiles, repair counts and held-out classifier results. Dedupe and real-match rejection are applied to both random and ranked variants.

Cached published seed-42 controls were verified exactly; new RF fits use A frozen preprocessing and documented data matrices. Test row features exclude labels and IDs for overlap checks. All generated and real training rows retain their class labels; only synthetic records are appended.
