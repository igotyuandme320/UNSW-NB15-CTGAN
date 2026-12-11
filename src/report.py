"""Render actual outputs and a relative-path, SHA-256 local delivery manifest."""
import json
import pandas as pd
from common import ROOT, LOCAL, RESULTS, CONFIG, sha, save_json

def table(df):
    df = df.copy()
    for c in df:
        if pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].map(lambda x: f'{x:.6f}')
    return '| ' + ' | '.join(df.columns) + ' |\n|' + '|'.join(['---']*len(df.columns)) + '|\n' + '\n'.join('| ' + ' | '.join(map(str, row)) + ' |' for row in df.to_numpy())

def main():
    comparison = pd.read_csv(RESULTS / 'four_method_comparison.csv')
    targets = pd.read_csv(RESULTS / 'per_class_comparison.csv')
    targets = targets.loc[targets.attack_cat.isin(CONFIG['quotas'])]
    delta = pd.read_csv(RESULTS / 'ctgan_deltas.csv')
    audit = json.loads((RESULTS / 'input_audit.json').read_text())
    env = json.loads((RESULTS / 'environment.json').read_text())
    timing = json.loads((RESULTS / 'timings.json').read_text())
    sampling = json.loads((RESULTS / 'sampling.json').read_text())
    generation = json.loads((RESULTS / 'generation_status.json').read_text())
    sizes = pd.read_csv(RESULTS / 'training_size_comparison.csv')
    if generation['quota_complete']:
        quota_en = 'All four requested quotas are complete, so CTGAN and SMOTENC now have the same augmentation counts. Generated classes were never reassigned and training rows were never copied to fill quotas.'
        quota_cn = '四个目标类的新增数量已与 SMOTENC 一致。没有改写生成类别或复制训练行补齐。'
    else:
        quota_en = 'Some fixed candidate caps were reached. These scores describe underfilled augmentation and cannot establish a matched-quota advantage.'
        quota_cn = '部分配额仍有缺额，以下分数不构成严格同配额对照。'
    accepted_text = ', '.join(f"{r['attack_cat']} {r['accepted']}/{r['quota']}" for r in sampling['classes'])
    quality = pd.read_csv(RESULTS / 'quality.csv')
    raw_quality = quality.loc[(quality.method == 'CTGAN') & (quality.stage == 'before_repair_paired_to_accepted')]
    repair_fraction = raw_quality.semantic_bounds_violation_rows.sum() / raw_quality.rows.sum()
    hit_text = ', '.join(f"{r['attack_cat']} {100*r['label_hits']/r['candidates']:.4f}%" for r in sampling['classes'])
    score = comparison.copy()
    for c in score.columns[1:]:
        score[c] *= 100
    target_display = targets[['method', 'attack_cat', 'precision', 'recall', 'f1-score', 'hits', 'support']].copy()
    for c in ['precision', 'recall', 'f1-score']:
        target_display[c] *= 100
    target_delta = []
    for cat in CONFIG['quotas']:
        subset = targets.loc[targets.attack_cat.eq(cat)].set_index('method')
        for baseline in ['Original', 'Class Weight', 'SMOTENC']:
            target_delta.append({'attack_cat': cat, 'baseline': baseline, 'precision_delta_pp': (subset.loc['CTGAN','precision']-subset.loc[baseline,'precision'])*100, 'recall_delta_pp': (subset.loc['CTGAN','recall']-subset.loc[baseline,'recall'])*100, 'f1_delta_pp': (subset.loc['CTGAN','f1-score']-subset.loc[baseline,'f1-score'])*100})
    target_delta = pd.DataFrame(target_delta)
    target_delta.to_csv(RESULTS / 'target_class_deltas.csv', index=False)
    path = ROOT / 'docs/RESULTS.md'
    text = f'''# Member B: measured CTGAN experiment

**Quota status: {'complete' if generation['quota_complete'] else 'PARTIAL, fixed candidate caps reached'}.** The formal model completed all 50 epochs. Actual accepted synthetic rows: **{generation['actual_synthetic_rows']}**, requested: {generation['requested_synthetic_rows']}, shortfall: **{generation['shortfall']}**. Counts (accepted/requested): {accepted_text}. The evaluated augmented set has **{generation['actual_augmented_rows']} rows**. {quota_en}

## Sampling correction and provenance

Version 1 is superseded and preserved under `archive/v1/` and the immutable `member-c-handoff-v1` Release. CTGAN 0.12.1's named-condition helper indexed its zero-filled matrix-start array instead of its conditional-start array. On this fitted model the attack-class block starts at 161, while v1 activated positions in the protocol block. The training sampler used the correct conditional offsets, so its original 50-epoch fitted model was retained unchanged. Version 2 uses a small, tested generation-only adapter and regenerates all four classes with seed 42. It does not relabel outputs or alter fitted weights. Regression tests reproduce the upstream failure and verify the fix, including unchanged training conditions. See `results/conditioning_bug_reproduction.json`, `results/conditioning_audit.json` and `src/test_conditioning.py`.

After the offset correction, the initial 20,000-candidate Worms cap yielded 69 actual Worms records. Before the final sampling pass the minimum candidate cap was registered as 100,000 to complete the user's requested quotas. This change was based on actual generated label counts, not validation scores. The model, its seed, RF and quality rules were unchanged. `results/sampling_protocol_v2.json` records this continuation; diagnostic intermediate outputs are retained locally.

## Fixed method (English)

We trained one joint CTGAN ({env['packages']['ctgan']}) from scratch for 50 epochs using all 140,174 original training rows, 42 raw input features and the discrete conditional column `attack_cat`. The binary `label` was excluded. `proto`, `service`, `state`, `attack_cat`, `is_ftp_login` and `is_sm_ips_ports` were modeled as discrete variables. The seed was 42, batch size 500 and pac 10. Other parameters are recorded in `results/environment.json` and `config/experiment.json`. The two-epoch, 1,000-row smoke run used a separate model and is not a reported full experiment. No validation or official-test rows were used to fit or select the generator, sampling rules or hyperparameters.

We accepted a generated record only when its actual `attack_cat` equaled the requested condition. We rejected nonfinite numeric values and unknown categorical values. We clipped numeric fields at zero, rounded count/integer fields, and enforced documented integer-width limits for TTL, TCP window and TCP sequence fields. Empirical training maxima were not selection thresholds. The observed FTP-login values 2 and 4 were retained. We derived `label` from the actual class, never overwrote `attack_cat`, and never copied training rows to fill quotas. Per-class candidate caps were fixed before sampling. The original training rows and grouped split were preserved.

We appended the accepted records to the original training data in its original order. We reused A's fitted StandardScaler/OneHotEncoder (194 output columns) and trained RandomForestClassifier with 100 trees, random_state=42, class_weight=None and n_jobs=-1, matching A's other RF defaults. Validation order was unchanged. Ten-class metrics and one-vs-rest macro FPR were recomputed from A's saved predictions and checked against its summaries, confusion matrices and comparison table. A's three baseline evaluations were preserved.

## Measured validation scores

All values below are percent; target-four F1 is an unweighted mean across Analysis, Backdoor, Shellcode and Worms. Source CSVs retain unrounded fractional scores.

{table(score)}

Actual training sizes:

{table(sizes)}

CTGAN minus each baseline, computed before rounding (percentage points):

{table(delta)}

## Target classes

Precision, recall and F1 below are percent. Hits are confusion-matrix diagonal counts; Worms support is 22, so read its hits as hits/22.

{table(target_display)}

Per-class changes (percentage points):

{table(target_delta)}

## Sampling and quality

Actual conditional-label hit rates were {hit_text}. Among accepted records, {repair_fraction*100:.4f}% had raw semantic-bound violations requiring repair. These remain substantial generator-quality limitations despite zero final nonfinite/illegal/integer violations. Distribution mismatches and substantial postprocessing limit sample representativeness. Metric changes are observations from one fixed run; quality checks do not establish the cause of a particular score change.

{table(pd.DataFrame(sampling['classes']).drop(columns='returned_label_counts'))}

Quality checks use the same rules for both methods and only 42 input columns for duplication/matching. The all-label-matched candidate stage includes records before any repair/rejection; the paired before/after stages correspond to the final accepted records. `synthetic_duplicate_rows_all` counts all members of within-class duplicate groups; `synthetic_duplicate_excess` counts the excess copies; the across-all-classes column additionally detects duplicates crossing class labels. Every raw candidate, including actual wrong-label outputs, is retained locally in `local/full/candidates_*.csv`; wrong labels are counted in `sampling.json` and excluded. SMOTENC's original exported samples were audited without changing A's baseline. Applying the same repairs to SMOTENC is an audit-only comparison, not a fourth rerun of A's RF.

{table(quality)}

See `results/quality_quantiles.csv` for within-class packet/byte quantiles and `results/quality_frequencies.csv` for protocol/service/state frequencies, including raw and repaired outputs. Validity and nonduplication do not establish realistic joint network behavior.

## Split integrity and limitations

Both input CSV hashes equal the supplied originals. The exact 42-feature train/validation intersection is {audit['exact_feature_overlap_rows']} rows. Training has {audit['train']['duplicate_feature_excess']} duplicate-feature excess rows, {audit['train']['conflicting_label_groups']} feature-identical groups with conflicting attack labels ({audit['train']['rows_in_conflicting_label_groups']} rows); validation has {audit['validation']['conflicting_label_groups']} such groups ({audit['validation']['rows_in_conflicting_label_groups']} rows). Group-internal repeats and label conflicts were retained. Different labels attached to identical inputs cannot be resolved by a deterministic feature-only classifier; no conflict cleaning was added.

Results use one seed and one fixed configuration, without uncertainty estimates or hyperparameter search. Postprocessing changes generated distributions; both before/after audits are reported. A condition request is not guaranteed to produce that label, hence actual-label filtering and candidate accounting. No official test version was extracted or evaluated. Device kernels may vary across PyTorch/hardware despite seeding, so reruns may differ numerically. Baseline timing values belong to A's original environment; B's measured stage times are below.

## Runtime and environment

Python {env['python']}, PyTorch {env['packages']['torch']}, device `{env['device']}`, {env['torch_threads']} CPU threads. Package lock and actual constructor/RF parameters are included.

{table(pd.DataFrame([{'stage': k, 'seconds': v} for k,v in timing.items()]))}

## Local row-level delivery

`local/DELIVERY_MANIFEST.csv` and `results/delivery_manifest.csv` list relative paths, bytes and SHA-256. They include the saved CTGAN and RF models, row predictions, candidate outputs, accepted synthetic CSV, augmented training CSV and full logs. These files are intentionally excluded from Git; `bash run.sh /path/to/GAN_NIDS_Member_A.zip` regenerates them. `results/input_manifest.json` lists extracted A sources. The archive remains untouched beside this directory.
'''
    path.parent.mkdir(exist_ok=True)
    path.write_text(text)
    ctgan = comparison.set_index('Method').loc['CTGAN']
    def direction(value):
        return '提高' if value > 0 else '下降' if value < 0 else '持平'
    outcome = [f"相对 {r.baseline}，十类 Macro-F1 {direction(r.macro_f1_delta_percentage_points)} {abs(r.macro_f1_delta_percentage_points):.4f} 个百分点。" for r in delta.itertuples(index=False)]
    class_notes = []
    for cat in CONFIG['quotas']:
        subset = targets.loc[targets.attack_cat.eq(cat)].set_index('method')
        row = subset.loc['CTGAN']
        comparisons = []
        for baseline in ['Original', 'Class Weight', 'SMOTENC']:
            difference = (row['f1-score'] - subset.loc[baseline, 'f1-score']) * 100
            comparisons.append(f"对 {baseline} 的 F1 {difference:+.4f} pp")
        class_notes.append(f"- **{cat}**：Precision {row['precision']*100:.4f}%，Recall {row['recall']*100:.4f}%，F1 {row['f1-score']*100:.4f}%；命中 {int(row['hits'])}/{int(row['support'])}。" + '；'.join(comparisons) + '。')
    medians = pd.read_csv(RESULTS / 'quality_quantiles.csv')
    medians = medians.loc[medians['quantile'].eq(.5) & medians.method.isin(['Real training', 'CTGAN after', 'SMOTENC original'])]
    median_table = medians.pivot(index=['attack_cat','feature'],columns='method',values='value').reset_index()
    tv = pd.read_csv(RESULTS / 'quality_distribution_distance.csv')
    tv = tv.loc[tv.method.isin(['CTGAN after', 'SMOTENC original'])]
    cn = f'''# CTGAN 对照实验实测摘要

**配额状态：{'完成' if generation['quota_complete'] else '未全部完成，触及预设候选上限'}。** 实收 {generation['actual_synthetic_rows']} 行，目标 {generation['requested_synthetic_rows']} 行，缺额 {generation['shortfall']} 行；增强训练表实际为 {generation['actual_augmented_rows']} × 44。各类“实收/目标”：{accepted_text}。{quota_cn}

## v2 采样修正与保留记录

v1 已被本版替代，汇总保存在 `archive/v1/`，原 Release `member-c-handoff-v1` 保持不变。定位发现 CTGAN 0.12.1 的命名条件采样函数读取了全零的矩阵偏移数组；本模型 attack_cat 条件块实际从 161 开始，v1 却激活了 proto 条件区。训练函数使用的是正确条件偏移，因此保留原 50 epochs 模型及其权重，增加仅作用于采样的偏移适配器，再从 seed 42 重新生成四类。没有修改任何生成类别。回归测试复现原错误，并验证修正及训练条件不变。

修正后初始 Worms 20,000 候选仍只得到 69 行；为完成本次补全要求，最终采样前将最低候选上限固定为 100,000。调整依据仅为生成标签命中数，模型、种子、质检和 RF 均未根据验证分数选择。初次修正上限下的诊断输出保存在本地；最终协议和条件向量证据见 `sampling_protocol_v2.json`、`conditioning_audit.json`。

正式模型已完成 50 epochs，使用全部 140,174 行训练数据。2 epochs、1,000 行的试跑独立保存，不计入正式结果。CTGAN 十类 Macro-F1 为 **{ctgan['Macro F1']*100:.4f}%**，Accuracy 为 **{ctgan['Accuracy']*100:.4f}%**；四个目标类的等权平均 F1 为 **{ctgan['Target Four Mean F1']*100:.4f}%**。

{' '.join(outcome)} 差值由未舍入分数计算，完整值保存在 CSV。本轮只有一个随机种子和一套固定配置，不能据此断言稳定提升或方法优劣。

## 四方法统一评估（%）

{table(score)}

{table(sizes)}

三组基线均已从 A 保存的 35,167 行预测重算，并核对原始行序、摘要、按类指标、混淆矩阵和 comparison 表。Original / Class Weight / SMOTENC 的 Macro-F1 四舍五入分别为 55.65% / 57.30% / 55.02%。

## 四个目标类的得失

{chr(10).join(class_notes)}

Worms 验证支持数仅 22，一个命中就改变 Recall 约 4.55 个百分点。F1 同时受误报和漏报影响，不能仅按 Recall 判断增强价值。

## 样本质量与分布

实际条件标签命中率为 {hit_text}。最终接受样本中，原始输出有 {repair_fraction*100:.4f}% 存在字段语义越界并需修复。清理后合法性检查通过，并不代表原始生成质量良好。分布偏移和大量后处理仍限制样本代表性，单次实验不能把分数变化归因于某一个质量因素。

四类分别条件采样，按实际返回的 attack_cat 接收，未改写其他类别以凑配额。各类实收/目标为 {accepted_text}，共 {generation['actual_synthetic_rows']} 行；增强表 {generation['actual_augmented_rows']} × 44，原训练 CSV 字节完整保留为前缀，再追加合成行。`results/sampling.json` 记录候选、命中、修复、拒绝、剩余有效候选和上限。

同一套质检对比两种生成方法，整数容差为 1e-6。CTGAN 处理前表与最终接受样本逐行对应；全部候选另外保存在本地。SMOTENC 的处理后统计仅用于说明相同修复规则的效果，A 的基线模型与分数保持原样。数值型标志按训练词表处理，is_ftp_login 中的 2、4 被保留，不强制视为二值。

{table(quality[['method','stage','attack_cat','rows','nonfinite_numeric_rows','illegal_category_rows','negative_packet_byte_rows','noninteger_rows','synthetic_duplicate_excess','real_training_exact_match_fraction']])}

包数和字节数中位数如下；完整分位数在 `quality_quantiles.csv`：

{table(median_table)}

协议、服务、状态与同类真实训练数据的总变差距离如下（0 表示相同频率，1 表示没有重叠）；完整频率在 `quality_frequencies.csv`：

{table(tv)}

语义合法和没有完全重复并不能证明联合流量关系真实；后处理也会改变分布。质量表可用于解释生成数据的偏移，不能单独建立指标变化的因果关系。

## 运行边界与交付

训练与验证的 42 特征完全相同行交集为 0；两份原 CSV SHA-256 均正确。训练集中保留 {audit['train']['conflicting_label_groups']} 个标签冲突特征组（{audit['train']['rows_in_conflicting_label_groups']} 行），验证集保留 {audit['validation']['conflicting_label_groups']} 个（{audit['validation']['rows_in_conflicting_label_groups']} 行）。相同输入而标签不同，限制了仅按特征分类的可辨识性。本轮未清理这些冲突或组内重复。

验证数据没有参与模型选择、生成或样本筛选；官方测试集及其去重版本均未提取和使用。MPS 内核的跨设备/版本数值一致性没有保证。GAN、采样、质检、RF 训练和预测分别计时，见 `timings.json`。

Git 只提交代码、配置、文档、汇总表和哈希清单。模型、逐行预测、合成表、增强训练表和完整日志保存在 `local/`，路径、大小及 SHA-256 见 `local/DELIVERY_MANIFEST.csv`（仓库副本为 `results/delivery_manifest.csv`）。复跑：`bash run.sh /path/to/GAN_NIDS_Member_A.zip`。
'''
    (ROOT / 'docs/RESULTS_CN.md').write_text(cn)
    save_json(RESULTS / 'result_summary.json', {'ctgan_macro_f1': ctgan['Macro F1'], 'ctgan_accuracy': ctgan['Accuracy'], 'target_four_mean_f1': ctgan['Target Four Mean F1'], 'comparisons': delta.to_dict(orient='records')})
    # Canonical experiment files only. Exclude derived ZIPs/downloads and C's refit
    # so a package that embeds this manifest cannot become a hash self-reference.
    paths = [f for base in [LOCAL / 'member_a', LOCAL / 'full', LOCAL / 'smoke'] for f in base.rglob('*') if f.is_file()]
    paths += [LOCAL / 'logs' / name for name in ['prepare.log', 'critical_checks.log', 'full.log', 'smoke_v2.log', 'full_v2_complete.log', 'evaluate_v2_complete.log'] if (LOCAL / 'logs' / name).exists()]
    manifest = [{'path': str(f.relative_to(ROOT)), 'bytes': f.stat().st_size, 'sha256': sha(f)} for f in sorted(paths)]
    pd.DataFrame(manifest).to_csv(LOCAL / 'DELIVERY_MANIFEST.csv', index=False)
    pd.DataFrame(manifest).to_csv(RESULTS / 'delivery_manifest.csv', index=False)
    save_json(RESULTS / 'delivery_status.json', {'formal_epochs_completed': json.loads((RESULTS / 'training.json').read_text())['epochs_completed'], 'quota_complete': generation['quota_complete'], 'actual_synthetic_rows': generation['actual_synthetic_rows'], 'actual_augmented_rows': generation['actual_augmented_rows'], 'shortfall': generation['shortfall'], 'input_integrity_checked': True, 'baseline_predictions_verified': True, 'official_test_used': False, 'local_manifest_entries': len(manifest)})
    print('Wrote measured report and artifact manifest.')

if __name__ == '__main__':
    main()
