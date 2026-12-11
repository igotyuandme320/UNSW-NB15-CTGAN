# UNSW-NB15-CTGAN

## Completed v2 experiment

The corrected final run fills all four quotas: **3,992 × 44 synthetic rows** and **144,166 × 44 augmented training rows**. It reuses the unchanged seed-42, 50-epoch joint model trained on all 140,174 training rows (batch size 500, pac 10). A generation-only adapter corrects CTGAN 0.12.1 named-condition offsets. Actual output labels are always checked; no relabeling or copying fills quotas.

| Method | Accuracy | Macro F1 | Target Four Mean F1 |
|---|---|---|---|
| Original | 82.295902 | 55.645812 | 29.179935 |
| Class Weight | 79.278869 | 57.302570 | 29.741391 |
| SMOTENC | 81.257998 | 55.020304 | 28.416104 |
| CTGAN | 82.506327 | 56.715702 | 31.940328 |

Scores are percent. The original three baselines are verified against A's saved predictions. Class Weight still has the highest ten-class Macro-F1. Worms hits: **3/22**. A single seed and substantial generation postprocessing limit conclusions.

[Direct Member C PDF](output/pdf/Member_B_to_Member_C_CTGAN_v2.pdf) · [Member C handoff](handoff/member_c/README.md) · [Download v2 Release](https://github.com/igotyuandme320/UNSW-NB15-CTGAN/releases/tag/member-c-handoff-v2) · [Chinese measured report](docs/RESULTS_CN.md) · [English method and full tables](docs/RESULTS.md)

Version 1 is superseded because the upstream named-condition helper selected a protocol condition instead of the requested attack class. Its aggregates are retained in [archive/v1](archive/v1/README.md), and the v1 Release remains unchanged. The training sampler used correct offsets, so the original 50-epoch model was retained. The fix is covered by regression tests. Before the final pass, the minimum candidate cap was set to 100,000 based on label-hit counts; no validation-score model selection was used.

## Reproduce the experiment from A's ZIP

Requires Python 3.12 and uv. From this directory:

```bash
bash run.sh /path/to/GAN_NIDS_Member_A.zip
```

Optional second argument: auto, cpu, mps or cuda. This retrains CTGAN from scratch, runs the independent two-epoch smoke model, verifies conditional offsets, samples the fixed quotas, audits both CTGAN and SMOTENC, reuses A's 194-column preprocessor and evaluates the fixed 100-tree RF. Package versions are pinned. The installer defaults to the Tsinghua PyPI mirror; override MEMBER_B_PYPI_INDEX if needed. Device kernels may differ across systems despite fixed seeds.

To reproduce only RF evaluation from the published synthetic records, follow the handoff guide. It uses requirements-eval.lock and requires no PyTorch or CTGAN.

## Saved-model resampling

```bash
.venv/bin/python -m unittest discover -s src -p 'test_*.py' -v
.venv/bin/python src/generate.py --mode full --sample-only
.venv/bin/python src/evaluate.py
.venv/bin/python src/report.py
.venv/bin/python src/verify.py --require-full-quotas
```

The adapter is installed at generation time. Always use the repository entry point for a saved checkpoint; plain upstream CTGAN.sample still has the named-condition offset defect in version 0.12.1.

## PDF reproduction

```bash
uv venv --python 3.12 .venv-pdf
uv pip install --python .venv-pdf/bin/python -r requirements-pdf.lock
.venv-pdf/bin/python src/make_member_c_pdf.py
```

The PDF uses an installed Unicode CJK font (Arial Unicode on the measured macOS environment). The delivered PDF embeds the font. Final pages were rendered with Poppler and visually checked; the standalone confusion-matrix figure is under output/figures.

## Local artifacts and boundaries

Current models, candidate rows, accepted synthetic records, augmented training CSV and row predictions are under local/full. Canonical file sizes and SHA-256 are in results/delivery_manifest.csv and local/DELIVERY_MANIFEST.csv. Old row artifacts remain under local/archive/v1/full. Derived ZIPs and C's independent refit have separate manifests so checksums cannot recursively depend on the bundle itself.

Only synthetic rows, paired pre-repair rows and label-only validation predictions are attached to the private GitHub Release. Real traffic rows, complete augmented training tables, models, the A ZIP, environments, credentials and private machine paths are excluded. C reconstructs the augmented table from its own A archive and verifies its SHA-256. Official test data are never extracted or used.

Implementation: [sdv-dev/CTGAN](https://github.com/sdv-dev/CTGAN), pinned 0.12.1; inspect src/ctgan_conditioning.py and results/conditioning_audit.json for the narrow sampling correction.
