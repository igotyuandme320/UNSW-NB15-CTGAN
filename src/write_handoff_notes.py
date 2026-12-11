"""Keep the active README and C handoff aligned with the measured result tables."""
import json
import pandas as pd
from common import ROOT, RESULTS
from report import table

def main():
    compare = pd.read_csv(RESULTS/'four_method_comparison.csv')
    display = compare[['Method','Accuracy','Macro F1','Target Four Mean F1']].copy()
    for c in display.columns[1:]: display[c] *= 100
    count = pd.read_csv(RESULTS/'class_distribution.csv')
    count = count.loc[count.attack_cat.isin(['Analysis','Backdoor','Shellcode','Worms'])]
    own = pd.read_csv(RESULTS/'per_class_comparison.csv')
    worm = own.loc[own.method.eq('CTGAN') & own.attack_cat.eq('Worms')].iloc[0]
    url = 'https://github.com/igotyuandme320/UNSW-NB15-CTGAN'
    release = url+'/releases/tag/member-c-handoff-v2'
    common = f'''The corrected final run fills all four quotas: **3,992 × 44 synthetic rows** and **144,166 × 44 augmented training rows**. It reuses the unchanged seed-42, 50-epoch joint model trained on all 140,174 training rows (batch size 500, pac 10). A generation-only adapter corrects CTGAN 0.12.1 named-condition offsets. Actual output labels are always checked; no relabeling or copying fills quotas.

{table(display)}

Scores are percent. The original three baselines are verified against A's saved predictions. Class Weight still has the highest ten-class Macro-F1. Worms hits: **{int(worm['hits'])}/22**. A single seed and substantial generation postprocessing limit conclusions.
'''
    root=f'''# UNSW-NB15-CTGAN

## Completed v2 experiment

{common}
[Direct Member C PDF](output/pdf/Member_B_to_Member_C_CTGAN_v2.pdf) · [Member C handoff](handoff/member_c/README.md) · [Download v2 Release]({release}) · [Chinese measured report](docs/RESULTS_CN.md) · [English method and full tables](docs/RESULTS.md)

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
'''
    (ROOT/'README.md').write_text(root)
    guide=f'''# Member B - Member C 全配额交接（v2）

[下载 v2 Release]({release}) · [直接阅读交接 PDF](../../output/pdf/Member_B_to_Member_C_CTGAN_v2.pdf) · [完整中文报告](../../docs/RESULTS_CN.md)

**使用本版全配额结果；v1 已归档，不再作为正确条件采样的 CTGAN 对照。** 模型仍为原 50 epochs 联合模型，修正条件向量偏移后从 seed 42 重新生成四类，最终全部补足。

{table(count)}

合成表 **3,992 × 44**；增强训练表 **144,166 × 44**。其余六类数量不变，原始训练 CSV 的全部字节保留为前缀。42 个输入特征加 attack_cat 与 label；label 由实际 attack_cat 派生。

## 实测结果（%）

{table(display)}

Worms 命中 **{int(worm['hits'])}/22**。四目标类平均 F1 与十类 Macro-F1 分开报告；Class Weight 仍是十类 Macro-F1 最高的方法。原始三组基线已用 A 的逐行预测核验。不能把单次结果理解为稳定提升。

## 下载后直接使用

ZIP 包含 payload/ctgan_synthetic.csv、payload/ctgan_before_repair.csv、payload/predictions.csv（35,167 行）、全部汇总表、质检、代码、依赖锁和六页交接 PDF。MANIFEST.csv 核对包内每个文件；SHA256SUMS 核对整个 ZIP。

```bash
gh repo clone igotyuandme320/UNSW-NB15-CTGAN
cd UNSW-NB15-CTGAN
gh release download member-c-handoff-v2 --dir local/member_c_handoff
(cd local/member_c_handoff && shasum -a 256 -c SHA256SUMS)
uv venv --python 3.12 .venv-eval
uv pip install --python .venv-eval/bin/python --index-url https://pypi.tuna.tsinghua.edu.cn/simple -r requirements-eval.lock
.venv-eval/bin/python src/member_c_handoff.py verify
.venv-eval/bin/python src/member_c_handoff.py evaluate --archive /path/to/GAN_NIDS_Member_A.zip
```

只需 9 个下游依赖，无需重训 GAN。C 入口仅提取四个必要 A 输入，核验其 SHA-256；重建增强表并核对整表 SHA-256，使用 A 的 194 维预处理器和相同 RF 参数再拟合。重建、预测和独立复核记录写入 local/member_c_evaluation，不覆盖 B 的正式结果。A 已解压到 local/member_a 时可省略 --archive。

逐行预测按 validation_row（0 起始）对应 A 原 validation.csv；Actual、Predicted 是类别标签，不含真实流量特征。RF 为 n_estimators=100、random_state=42、class_weight=None、n_jobs=-1。FPR 为十类 one-vs-rest 等权平均。

## 必须保留的修正与局限

CTGAN 0.12.1 命名条件函数用了全零 matrix-start 偏移。本模型 attack_cat 条件区从 161 开始，原函数却激活了 proto 条件。训练采样函数不受此错影响；v2 只修正生成条件，不改变权重或输出标签。回归测试已复现旧错并验证新行为。原 20,000 Worms 候选上限在修正后只收到 69 行；本次最终采样前把最低上限固定为 100,000，依据是标签命中而非验证分数。最终候选、命中、拒收、修复和接受数见 sampling.json。

约 96% 原始接受样本存在语义越界并需后处理。清理后合法性不等于真实网络联合关系。整数容差 1e-6，is_ftp_login 训练中的 2、4 保留，经验范围与字段定义分开。训练/验证组内重复和标签冲突保留，42 特征交集为 0。只有一个种子；Worms 支持数仅 22。所有官方测试集版本未参与。

真实行、全部增强训练表、模型和 A 原 ZIP 仍不上传；C 用 A 输入本地重建。package_manifest.csv、release.json、evaluation_check.json 记录下载清单、资产校验和独立验收。旧版 Release 和 archive/v1 保存原结果及来源。
'''
    (ROOT/'handoff/member_c/README.md').write_text(guide)
    (ROOT/'docs/EXECUTION_NOTES.md').write_text('''# Execution notes: final v2

- Required A inputs were extracted separately; original split hashes, grouped-row order, 42-feature non-overlap and all 194 preprocessing names were verified. Neither official test version was extracted.
- One joint CTGAN completed 50 epochs on 140,174 rows, seed 42, batch 500, pac 10. The original checkpoint is reused unchanged in v2; its SHA-256 is recorded in conditioning_audit.json. A separate two-epoch smoke model is rerun with the corrected sampling entry point.
- The local CTGAN 0.12.1 named-condition helper used a zero-filled matrix-start array. Its attack_cat requests activated protocol positions 1, 2, 4 and 8, while the correct target positions are 162, 163, 165 and 169. Training uses correct conditional-start offsets, so no generator refit was necessary. The adapter changes only named-condition-vector generation and never overwrites output labels.
- The regression test failed on the upstream second-discrete-column case, then all three tests passed with the adapter, including unchanged training conditions. The full fitted model independently verifies all four target vector indices.
- The first corrected pass with a 20,000 Worms cap produced 69 Worms rows; a diagnostic RF evaluation was run and retained under local/diagnostics/fixed_cap_20k. Before the final pass, the candidate minimum was set to 100,000 based only on returned label counts, to complete the requested quota. Model, RF, seed and quality rules were not selected using validation scores.
- Final corrected sampling filled all 3,992 rows; enhanced training has 144,166 rows and the original CSV as an exact byte prefix. Full sampling and evaluation logs have v2_complete in their names. Training time remains that of the original completed 50-epoch fit.
- Original v1 aggregate outputs, handoff metadata and configuration are under archive/v1; row-level outputs and both models are retained locally under local/archive/v1/full. The v1 GitHub Release is unchanged and explicitly superseded.
- The PDF is generated from measured CSV/JSON outputs, embeds a Unicode CJK font, and is rendered with Poppler for visual checking. PDF tools are isolated in .venv-pdf. C evaluation uses .venv-eval and nine pinned packages, without CTGAN or PyTorch.
- Git excludes real traffic rows, complete augmented training tables, model files, environments, credentials and private paths. The new private Release carries only synthetic records, paired pre-repair rows, label-only predictions, summaries, code and the PDF. Canonical and package manifests are separate to avoid checksum self-reference.
''')
    print('Wrote v2 README, C guide and execution notes from final metrics.')

if __name__=='__main__': main()
