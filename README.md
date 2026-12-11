# UNSW-NB15-CTGAN

This directory contains the fixed-config CTGAN control for Member A's grouped training/validation split. The formal configuration is seed 42, 50 epochs, batch size 500, pac 10; one joint model uses all 140,174 training rows. The official test set is excluded. A separate two-epoch smoke run precedes formal training.

**Measured quota shortfall:** all 50 formal epochs completed, but the fixed candidate caps produced 3,344 accepted rows (Analysis 1,577; Backdoor 1,403; Shellcode 346/904; Worms 18/108), leaving 648 rows unfilled. The evaluated augmented set has 143,518 rows. The requested 3,992-row synthetic / 144,166-row augmented delivery was not reached. Labels and caps were preserved. Scores describe this actual underfilled augmentation; a comparison at identical CTGAN/SMOTENC augmentation counts remains uncompleted.

Actual scores and limitations are in [docs/RESULTS.md](docs/RESULTS.md) and the [Chinese summary](docs/RESULTS_CN.md). Machine-readable comparison, per-class results, confusion matrices, quality audits, training losses, versions and timings are in [results/](results/).

## Member C handoff

The [Member C handoff guide](handoff/member_c/README.md) links the [downloadable results Release](https://github.com/igotyuandme320/UNSW-NB15-CTGAN/releases/tag/member-c-handoff-v1). The bundle contains accepted synthetic rows, paired pre-repair rows, validation label predictions, aggregate results and runnable code. Use the separate evaluation dependency lock to rebuild the augmented training set from A's supplied inputs and verify all predictions without training CTGAN again. Actual quota shortfalls remain explicit. Real traffic rows, full augmented training tables and models stay outside Git and the Release.

## Reproduce from Member A's ZIP

Requirements: Python 3.12, [uv](https://docs.astral.sh/uv/), adequate disk/memory, and the original `GAN_NIDS_Member_A.zip` obtained separately. The original ZIP is never edited. From this directory, run:

```bash
bash run.sh /path/to/GAN_NIDS_Member_A.zip
```

Optional second argument `cpu`, `mps` or `cuda` fixes the device; the default `auto` selects CUDA, then Apple MPS, then CPU. A supported GPU is recommended for the full run. All stages run sequentially and errors stop the command. Reaching a fixed sampling cap is explicitly reported as a partial quota status; evaluation continues on actual accepted rows. Device-specific kernels may yield numerical differences despite fixed seeds. A rerun starts both CTGAN models from scratch and overwrites B's generated outputs.

The installer defaults to the Tsinghua PyPI mirror used for the measured run. Set `MEMBER_B_PYPI_INDEX=https://pypi.org/simple` before the command to use the official index. All transitive versions are pinned in `requirements.lock`.

Individual stages after installation:

```bash
.venv/bin/python src/prepare.py --archive /path/to/GAN_NIDS_Member_A.zip
.venv/bin/python src/critical_checks.py
.venv/bin/python -u src/generate.py --mode smoke
.venv/bin/python -u src/generate.py --mode full
.venv/bin/python -u src/evaluate.py
.venv/bin/python src/report.py
.venv/bin/python src/verify.py
```

To resample a saved formal model without retraining, use `src/generate.py --mode full --sample-only`; it resets the sampling seed. Re-evaluate and regenerate the manifest afterward.

## Data and local delivery

`src/prepare.py` extracts only A's scripts, split CSVs, fitted preprocessor, feature names, SMOTENC synthetic CSV and results. It does not extract official test files. It verifies the supplied SHA-256 values, shapes, class counts, exact 42-feature split intersection, duplicate groups, label conflicts and all 194 feature names. A's baseline scripts are retained under `local/member_a/`.

Local artifacts are intentionally ignored by Git:

| Relative path | Contents |
|---|---|
| `local/member_a/` | Unmodified extracted A inputs and all three baseline results |
| `local/smoke/` | Separate smoke model, loss and candidate/sample files |
| `local/full/ctgan_model.pkl` | Formal trained generator |
| `local/full/ctgan_random_forest.joblib` | Evaluated classifier |
| `local/full/ctgan_synthetic.csv` | Actual accepted synthetic rows, A's 44-column order; measured 3,344 × 44 |
| `local/full/train_ctgan.csv` | Original CSV bytes preserved as prefix; measured 143,518 × 44 |
| `local/full/predictions.csv` | Validation row index, actual and predicted class |
| `local/full/candidates_*.csv` | All candidate outputs with actual model labels |
| `local/full/ctgan_before_repair.csv` | Raw counterpart of each accepted sample |
| `local/logs/` | Installation, smoke, formal training and evaluation logs |
| `local/DELIVERY_MANIFEST.csv` | Relative paths, byte sizes and SHA-256 |

A copy of the artifact manifest is committed as `results/delivery_manifest.csv`. No real traffic rows, augmented training tables, models, environments, ZIPs, credentials or machine-specific absolute paths belong in Git. Summaries have no row-level traffic. A's input archive must be transferred separately; use the single command above to regenerate complete artifacts.

## Implementation sources

- Mature open-source implementation: [sdv-dev/CTGAN](https://github.com/sdv-dev/CTGAN), pinned to 0.12.1.
- CTGAN supports Apple MPS in the selected release; see its [release history](https://github.com/sdv-dev/CTGAN/blob/v0.12.1/HISTORY.md).
- A's existing preprocessor and RF evaluation logic are reused, with scikit-learn 1.6.1. `results/baseline_verification.json` records checks against saved A predictions.

Per-column conversion rules are in `results/feature_schema.json`. Semantic nonnegativity/integer repairs are fixed from training fields. Empirical ranges are reported rather than used to select samples. The generated class is never reassigned to satisfy a requested condition. SMOTENC's original results remain unchanged; the additional repaired SMOTENC quality table is audit-only.
