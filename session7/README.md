# Session 7 CTGAN improvement experiments

This is the final improvement attempt for the generative-model project. It preserves all Session 6 results and user-edited PDF files. The full protocol was recorded before the new fit and committed before held-out evaluation. The outcome is reported for all planned methods, including negative results.

## Report writer entry points

- `output/Session7_Report_Writer_Handoff.pdf`: at least five pages of measured protocol, results, ablations, quality, cost, limitations and report-writing guidance.
- `docs/RESULTS.md`: all eight methods, validation and official test results, means and population SD across RF seeds.
- `docs/TO_REPORT_WRITER_CN.md`: concise Chinese conclusions, class-level gains/losses and instructions for assembling the group report.
- `docs/ENGLISH_METHOD.md`: report-ready English method and references.
- `docs/PRESENTATION_15MIN.md`: timed 15-minute Session 7 presentation outline.
- `results/all_runs.csv`, `mean_std.csv`, `paired_deltas.csv`: exact per-run values and paired differences in percentage points.
- `results/all_per_class.csv`, `worms_all_runs.csv`: class support, hits, precision, recall, F1 and one-vs-rest FPR.
- `results/quality.csv`, `categorical_distribution.csv`, `packet_byte_quantiles.csv`: validity, duplicates, class frequencies/entropy and packet/byte quantiles.
- `results/frozen_models.json`, `heldout_audit.json`, `verification.json`: freeze order, hashes, overlap and execution verification.

## Fixed improvement and ablations

The original raw-coordinate CTGAN checkpoint is reused. One new CTGAN is fitted with log1p coordinates on 37 nonnegative numeric fields; categorical columns and numeric flags remain discrete. Both checkpoints use seed 42, 50 epochs, batch 500 and pac 10. The existing verified conditional-offset adapter is retained.

Each representation produces the same five-times pool for two selectors: seeded random sampling or class-wise Isolation Forest inlier ranking. The IF models see only real outer-training records through A's frozen 194-column transform. Neither validation nor test features, labels or predictions enter candidate generation, scoring or selection. Both selectors reject exact real-feature matches and duplicate synthetic feature rows, then preserve candidate order in the selected subset. Four target quotas always total 3992 records; an incomplete pool fails instead of fabricating rows.

The eight comparisons are Original, Class Weight, SMOTENC, published CTGAN v2, Raw random5, Raw IF5, Log random5 and Log IF5. The latter was declared as the combined primary improvement before evaluation. The four factorial arms isolate representation and selection conditional on two fitted GAN checkpoints. v2 versus random5 also changes pool construction, so it cannot isolate IF alone.

RF seeds are 42, 43 and 44, with 100 trees and the original parameters. Balanced class weights apply only to Class Weight. The four historical seed-42 classifiers are reused and checked against their original validation predictions; other RFs are fitted anew. These repetitions measure downstream variability conditional on fixed generators, not multi-seed GAN stability.

All 24 classifiers and all generated datasets are frozen before final held-out parsing/evaluation. The validation set was already inspected in Session 6. A's official test_no_overlap subset (73791 rows) is checked for no exact predictor-row overlap with real training plus validation; IDs and both labels are excluded. It is never used for model or hyperparameter selection. All eight methods are reported on both splits.

## Reproduce the complete experiment

From the repository root, with Python 3.12, uv, A's original archive and adequate local resources:

```bash
bash session7/run.sh /path/to/GAN_NIDS_Member_A.zip
```

This may first reproduce Session 6 if its raw checkpoint is absent. Then it fits the full log GAN, produces both shared pools, fits all RFs, freezes them and evaluates both held-out sets. GPU access speeds up generation/training; actual devices, versions, losses and timings are recorded. The PDF uses the installed Arial Unicode font in the measured macOS environment. The historical model fit cost and new fit cost are separated. Pinned dependencies are in the repository locks.

Run this command in a fresh clone: it overwrites run-specific results. Seeds do not guarantee bit-identical GAN training across GPU platforms or versions; use the released selected CSVs for the exact measured downstream comparison. The published registration evidence remains in Git history. To rebuild only the PDF from existing tables:

```bash
uv venv --python 3.12 .venv-pdf
uv pip install --python .venv-pdf/bin/python -r requirements-pdf.lock
MPLCONFIGDIR=session7/tmp/mplconfig .venv-pdf/bin/python session7/src/make_pdf.py
```

The PDF is generated with ReportLab, not LaTeX; `src/make_pdf.py` is its editable source. On another OS, set `SESSION7_CJK_FONT` to a local Chinese TrueType font. The quality audit timing is a measured post-evaluation rerun of the same fixed audit, not a model-selection step.

## Use the handoff without retraining a GAN

Download the `session7-v1` Release assets from the public repository `igotyuandme320/UNSW-NB15-CTGAN`. The ZIP contains four selected synthetic tables and paired pre-repair values, all label-only prediction CSVs, aggregate results, source and PDF. It does not contain real train/test feature rows, full augmented tables, model files, environments or the A ZIP.

The ZIP supports the lightweight RF replay below. Full GAN reproduction uses a Git checkout, which also contains the complete Session 6 pipeline.

```bash
gh release download session7-v1 --repo igotyuandme320/UNSW-NB15-CTGAN --dir downloaded_session7
(cd downloaded_session7 && shasum -a 256 -c SHA256SUMS)
python3 session7/src/verify_package.py downloaded_session7/Session7_Report_Writer_Handoff.zip
```

To independently refit the primary seed-42 RF from the selected synthetic table, extract the ZIP into a temporary working directory. Install the nine evaluation packages from `requirements-eval.lock` and use the repository script below. No GAN library is required. This command extracts only necessary A inputs, uses A's saved preprocessor (does not refit it), and compares every validation and test prediction. On a different platform, any mismatches are recorded for diagnosis rather than replaced with original numbers.

```bash
uv venv --python 3.12 .venv-eval
uv pip install --python .venv-eval/bin/python -r requirements-eval.lock
.venv-eval/bin/python session7/src/replay_selected.py \
  --archive /path/to/GAN_NIDS_Member_A.zip \
  --synthetic /path/to/extracted/payload/log_IF/synthetic.csv \
  --expected-base /path/to/extracted/payload/predictions
```

## Interpretation limits

One GAN seed per representation, previously inspected validation, inherited label conflicts/repeated real rows, substantial postprocessing and density-ranking bias remain limitations. IF score gains are guaranteed by selection and do not independently prove better quality. Higher class-density scores may suppress legitimate rare modes. No statistical significance or universal method superiority follows from three RF seeds. The previous C Linux retraining claims have no raw artifacts here and are not treated as measured baselines. All canonical row/model artifacts remain local with size/SHA-256 manifests.
