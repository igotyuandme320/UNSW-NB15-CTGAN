# Session 7 improvement plan and execution checklist

Date: 2026-12-18. The user delegated the improvement plan and experiment execution. This protocol is recorded before new training or final evaluation. Existing Session 6 outputs and user-edited PDF files remain untouched.

## Goal and alternatives

We test whether improving numerical representation and training-only sample ranking improves CTGAN augmentation at the same four class quotas. Session 6 required semantic repairs for 3852/3992 accepted rows; feature-frequency drift motivates this experiment.

Alternatives considered: increasing epochs alone adds cost without addressing representation; changing RF class weights changes the downstream treatment; quality ranking alone cannot isolate numerical representation. We therefore use a two-by-two ablation: raw versus log1p generator coordinates, each with random versus Isolation Forest selection from a shared five-times candidate pool. The published CTGAN v2, Original, Class Weight and SMOTENC remain controls.

## Locked design

- Log1p applies to the 37 nonnegative numeric input columns excluding the two numeric flags. Categories and flags stay discrete. Invert with expm1, then use the original semantic repairs and actual-label acceptance. Raw numerical invalidity is measured after inverse transformation and before repair.
- One new joint log-coordinate CTGAN: all 140174 outer-training records, seed 42, 50 epochs, batch 500, pac 10; other parameters match v2. Reuse the unchanged raw checkpoint and its verified conditional-offset adapter.
- Collect five times each class quota, capped at max(1000000, pool_target*500) returned candidates. No changing output attack labels, training-row copying or validation-dependent acceptance. Remove exact real-training feature matches and duplicate synthetic input rows before selection; report any shortfall instead of fabricating rows.
- Fit one Isolation Forest per target class on real outer-training rows using A's frozen 194-column transform. Use its score_samples ranking to select the quota. The random control samples the identical pool, without replacement, using selection_seed 20261218. No score threshold or hyperparameter is selected using outer validation.
- Eight methods, downstream RF seeds 42/43/44; 100 trees, all defaults aligned with A, balanced class weights only in Class Weight. Seed-42 published classifiers are reused and checked against published validation predictions. Other seed repetitions are explicitly downstream RF repetitions, not GAN-seed replications.
- Freeze all RF classifiers and generated datasets, then evaluate all methods/seeds on unchanged validation and A's official test_no_overlap.csv. Confirm test features have no overlap with real training plus validation. No test-based selection or subsequent tuning.
- Report accuracy, macro P/R/F1, weighted F1, macro one-vs-rest FPR, per-class P/R/F1/support, four-target mean F1, Worms hits/support, per-seed and paired deltas, population standard deviations across the three RF seeds, quality/diversity and runtime. No significance claims from three RF seeds.

## Implementation plan

- [x] Test log transform inversion, label preservation and deterministic top-quota/random selection.
- [x] Audit original input/model hashes and preserve pre-existing user edits.
- [x] Fit the full 50-epoch log model; save model, epochs, environment, losses and logs.
- [x] Create raw/log shared 5x pools; score only against real training rows; materialize four exact-quota ablations.
- [x] Fit/save all RF models and freeze file/model hashes before held-out reads.
- [x] Recompute all held-out metrics; verify seed-42 controls and absence of real-feature overlap.
- [x] Create tables, figures, a report-writer PDF of at least five pages, English method text and a 15-minute presentation outline.
- [x] Package synthetic rows/predictions/summaries/scripts with hashes; exclude real rows, full augmented tables, models and environments from Git/public assets.
- [x] Verify the package and preserve old v2 and user edits. Public delivery is recorded by the `exp/session7-improvements` branch and `session7-v1` Release rather than a local publication checkbox.

Execution checkmarks were added after completion. The pre-evaluation plan remains in commit `bf9c4b2`; no experimental parameter in `config/protocol.json` changed during evaluation.

## Limits and reporting rule

Quality ranking may collapse diversity or reject valid rare modes. Log coordinates may harm useful numerical relationships. Results are delivered whether they rise or fall, and all planned variants are reported. The instructor's Session 7 requirement is an improvement attempt and complete research process, not a guaranteed positive result. C's previously described Linux retraining remains unverified without its raw files and is not used as an experimental baseline here.

Read-only builder review completed before final evaluation: shortfalls are failed/incomplete variants; overlap excludes IDs and both labels; IF-score gains are selection diagnostics, not independent quality evidence. Record packet/byte quantiles, categorical total variation and entropy, exact duplicates, repair rates and all downstream results. Attribute representation/ranking using the four factorial arms; v2 versus random5 additionally changes pool size and deduplication. Within each class, materialize both selected sets in original candidate order. Official test results had not been evaluated in B's prior workflow; this is qualified as a held-out check within this project, not proof that a public benchmark is globally unseen.
