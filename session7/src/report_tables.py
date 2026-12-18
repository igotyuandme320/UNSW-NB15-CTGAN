"""Produce report-ready numerical summaries and a source/row-artifact manifest."""
import json
import csv
from zipfile import ZipFile,ZIP_DEFLATED
import numpy as np
import pandas as pd
from core import *

METRICS=['Accuracy','Macro Precision','Macro Recall','Macro F1','Weighted F1','Macro FPR','Target Four Mean F1']

def main():
    runs=pd.read_csv(RESULTS/'all_runs.csv')
    assert len(runs)==48
    groups=runs.groupby(['split','method'],sort=False)
    means=groups[METRICS].mean()
    stds=groups[METRICS].std(ddof=0)
    summary=means.reset_index()
    for c in METRICS: summary[c+' std']=stds[c].to_numpy()
    summary['RF seeds']=3
    summary.to_csv(RESULTS/'mean_std.csv',index=False)
    contrasts=[('Log IF5',m) for m in CFG['methods'] if m!='Log IF5']
    contrasts += [('Raw IF5','Raw random5'),('Log random5','Raw random5'),('Log IF5','Raw IF5')]
    contrasts=list(dict.fromkeys(contrasts))
    deltas=[]
    for split in runs.split.unique():
        r=runs.loc[runs.split.eq(split)]
        for method,base in contrasts:
            a=r.loc[r.method.eq(method)].set_index('rf_seed')
            b=r.loc[r.method.eq(base)].set_index('rf_seed')
            for metric in METRICS:
                d=(a[metric]-b[metric])*100
                deltas.append({'split':split,'method':method,'baseline':base,'metric':metric,'mean_delta_pp':float(d.mean()),'std_delta_pp':float(d.std(ddof=0)),'positive_seed_count':int((d>0).sum()),'negative_seed_count':int((d<0).sum()),'paired_seeds':len(d),**{f'seed_{seed}_delta_pp':d.loc[seed] for seed in CFG['rf_seeds']}})
    pd.DataFrame(deltas).to_csv(RESULTS/'paired_deltas.csv',index=False)
    per=pd.read_csv(RESULTS/'all_per_class.csv')
    pc=per.groupby(['split','method','attack_cat'],sort=False)[['precision','recall','f1-score','support','TP','FPR']].mean().reset_index()
    pc.to_csv(RESULTS/'per_class_mean.csv',index=False)
    worm=per.loc[per.attack_cat.eq('Worms'),['split','method','rf_seed','TP','support','precision','recall','f1-score']]
    worm.to_csv(RESULTS/'worms_all_runs.csv',index=False)
    for method in CFG['methods']:
        m=runs.loc[runs.method.eq(method)]
        assert len(m)==6 and m['Macro F1'].between(0,1).all()
    docs=S7/'docs'
    docs.mkdir(exist_ok=True)
    md=['# Session 7 measured results','', 'Protocol: one GAN seed for each representation; three paired downstream RF seeds. Standard deviations are population SD across RF seeds, not GAN variability, confidence intervals or statistical significance. All methods were fixed before held-out reads. Session 6 validation had previously been inspected; test-no-overlap was not used for selection.','']
    for split in runs.split.unique():
        md += [f'## {split} (%)','', '| Method | Macro-F1 mean ± SD | Target-four F1 mean ± SD | Accuracy |','|---|---:|---:|---:|']
        for method in CFG['methods']:
            r=summary.loc[summary.split.eq(split)&summary.method.eq(method)].iloc[0]
            md.append(f"| {method} | {r['Macro F1']*100:.4f} ± {r['Macro F1 std']*100:.4f} | {r['Target Four Mean F1']*100:.4f} ± {r['Target Four Mean F1 std']*100:.4f} | {r['Accuracy']*100:.4f} |")
        md.append('')
    md+=['## Interpretation boundaries','', 'Log IF5 was the predeclared combined improvement, not selected as the best held-out result. Compare Raw IF5 versus Raw random5 and Log IF5 versus Log random5 to isolate ranking conditional on each fitted generator. Compare Log random5 versus Raw random5 for representation under random pool selection. CTGAN v2 versus Raw random5 also changes pool construction/deduplication, so that comparison cannot isolate ranking.','', 'A higher IF score is guaranteed by ranking and is not independent quality validation. Inspect categorical TV/entropy, packet/byte quantiles, repair counts and held-out classifier results. Dedupe and real-match rejection are applied to both random and ranked variants.','', 'Cached published seed-42 controls were verified exactly; new RF fits use A frozen preprocessing and documented data matrices. Test row features exclude labels and IDs for overlap checks. All generated and real training rows retain their class labels; only synthetic records are appended.']
    (docs/'RESULTS.md').write_text('\n'.join(md)+'\n')
    def get(split,method):return summary.loc[summary.split.eq(split)&summary.method.eq(method)].iloc[0]
    primary_val=get('validation','Log IF5');primary_test=get('test_no_overlap','Log IF5')
    base_val=get('validation','CTGAN v2');base_test=get('test_no_overlap','CTGAN v2')
    handoff=['# 给 C / 报告撰写人的交接','',
        'Session 7 的改进和实验已经实际跑完，不需要再训练一遍才能写报告。先看 PDF，再用 results 里的 CSV 制表。','',
        '## 本次做了什么','',
        '在原 CTGAN 上尝试两点改进：37 个非负数值字段先做 log1p；每类先生成五倍候选，再用只看真实训练数据的 Isolation Forest 排序选样。为了分清两点各自的作用，做了原始/log 表示 × 随机/IF 选样的四组消融。',
        '新 GAN 在全部 140,174 行真实训练数据上完成 50 轮；每个增强方案加入 3,992 行。共比较 8 种方法、RF 种子 42/43/44，在验证集和无重叠官方测试集上完成 48 组评估。','',
        '## 应该怎么写结论','',
        f"预设主方案 Log IF5 的验证集 Macro-F1 为 {primary_val['Macro F1']*100:.3f}%，原 CTGAN v2 为 {base_val['Macro F1']*100:.3f}%，变化 {(primary_val['Macro F1']-base_val['Macro F1'])*100:+.3f} 个百分点。",
        f"无重叠测试集分别为 {primary_test['Macro F1']*100:.3f}% 和 {base_test['Macro F1']*100:.3f}%，变化 {(primary_test['Macro F1']-base_test['Macro F1'])*100:+.3f} 个百分点。以上均为三 RF 种子均值。",
        '可以写：log 表示在本次测试中有帮助，但完整组合没有稳定提升；IF 排序效果不佳，可能过度偏向常见模式。类别加权仍是两套数据上 Macro-F1 最高的方法。不能写“CTGAN 全面超过传统方法”或“显著提升”。',
        'Log random5 的测试集均值更高，但它是预设消融之一，不能看过测试集后把它改称预设主方案。没有根据测试结果继续调参。','',
        '## 四个目标类的得失','',
        '| 划分 | 类别 | CTGAN v2 F1 % | Log IF5 F1 % | 差值 pp |','|---|---|---:|---:|---:|']
    for split in ['validation','test_no_overlap']:
        for cat in CFG['quotas']:
            sub=pc.loc[pc.split.eq(split)&pc.attack_cat.eq(cat)].set_index('method')
            a=float(sub.loc['Log IF5','f1-score'])*100;b=float(sub.loc['CTGAN v2','f1-score'])*100
            handoff.append(f'| {split} | {cat} | {b:.3f} | {a:.3f} | {a-b:+.3f} |')
    worm_hits={split:'、'.join(f"{int(r.TP)}/{int(r.support)}" for r in worm.loc[worm.method.eq('Log IF5')&worm.split.eq(split)].itertuples()) for split in ['validation','test_no_overlap']}
    handoff+=['',f"主方案 Worms 验证集命中数按 RF 42/43/44 为 {worm_hits['validation']}；测试集为 {worm_hits['test_no_overlap']}。不要混用两个支持数。",
        '测试集 Analysis F1 下降，Backdoor、Shellcode、Worms 上升。IF 分数升高是排序规则决定的，不等于生成质量已经得到独立证明。完整分布偏移、类别熵和包/字节分位数也已保存。','',
        '## 数据与复现口径','',
        '全程复用 A 已保存的预处理器，转换后仍为同序 194 列；没有重新拟合。原四组 seed42 的历史验证集预测全部核对一致。另用独立评估环境重训主方案 seed42 后，35,167 个验证预测和 73,791 个测试预测全部一致，见 independent_refit_verification.json。',
        'Session 6 的 55.65%、57.30%、55.02%、56.72% 是 seed42 单次验证结果。本次表格是三个 RF 种子的均值，不能把两种口径放在同一列却不标注。',
        '官方 test_no_overlap 只在生成数据及 24 个 RF 模型冻结后用于最终评估。它没有参与 GAN/RF 拟合、IF 拟合、候选筛选或模型选择。验证集之前已在 Session 6 看过，不应称作新的盲测集。',
        '每种表示只有一个 GAN 种子。三次 RF 重复不等于三次 GAN 实验，标准差不是置信区间，也不能证明统计显著性。组内真实重复和标签冲突原样保留；大量后处理及公开基准的局限需写入报告。','',
        '## 你接下来需要完成的报告工作','',
        '把 A 的数据/基线、前期文献背景和本交接的改进/消融合并为小组最终报告。建议至少 6 页：问题与相关工作 1 页、数据与基线 1 页、改进方法 1 页、主结果与消融 1-2 页、质量/局限/结论与参考文献 1-2 页。交接 PDF 是实验材料，不替代最终全组书面报告。',
        '十五分钟展示顺序在 PRESENTATION_15MIN.md，英文方法在 ENGLISH_METHOD.md。优先引用 mean_std.csv、paired_deltas.csv、all_per_class.csv、worms_all_runs.csv；所有图、PDF 和源代码都附上。',
        '公开 ZIP 提供合成行和逐行标签预测，真实流量行、完整增强训练表和模型仅保存在本地，路径/大小/SHA-256 见 delivery_manifest.csv。A 原包需要另行提供。','']
    (docs/'TO_REPORT_WRITER_CN.md').write_text('\n'.join(handoff))
    schema=json.loads((ROOT/'results/feature_schema.json').read_text())
    for column,rules in schema.items():
        rules['session7_log_representation']='log1p before GAN fit; expm1 before original semantic repair' if column in LOG_COLS else 'unchanged discrete vocabulary' if column!='label' else 'excluded from GAN; derive from actual attack_cat'
    save_json(RESULTS/'feature_schema.json',schema)
    english='''We evaluated two prespecified modifications to a conditional tabular GAN for UNSW-NB15: a log1p representation of 37 nonnegative numerical fields, and class-conditional training-only candidate ranking. The two numeric flags and four categorical/conditional fields retained their discrete training vocabularies. One log-coordinate joint CTGAN was fitted to all 140,174 outer-training rows for 50 epochs (seed 42, batch 500, pac 10), while the original corrected raw-coordinate checkpoint was reused. After inverse transformation, the same semantic repairs and actual-output-label acceptance were applied. Each representation supplied a shared five-times candidate pool per minority class; exact real-feature matches and synthetic feature duplicates were excluded. Seeded random selection and Isolation Forest inlier ranking then chose identical quotas from that pool. Isolation Forest was fitted separately within each real training class using A's frozen feature transform; no held-out rows or predictions entered ranking. All four ablations added Analysis 1,577, Backdoor 1,403, Shellcode 904 and Worms 108 records. The classifier transform produced the same 194 columns as A. We froze all data and 100-tree RF classifiers before evaluation; random_state values 42, 43 and 44 measure downstream variability conditional on each fitted generator. Published seed-42 controls were reused and checked against their original row predictions. All eight methods were evaluated on the unchanged 35,167-row validation split and A's 73,791-row official test subset without exact feature overlap with real training plus validation. We report all planned variants, paired RF-seed deltas, class metrics and sample-quality diagnostics. Only one GAN seed per representation was trained, so these repetitions do not establish generator stability. No held-out score selected a method, threshold or hyperparameter.'''
    (docs/'ENGLISH_METHOD.md').write_text('# Report-ready method\n\n'+english+'\n\nReferences: Xu et al., Modeling Tabular Data using Conditional GAN, NeurIPS 2019, https://proceedings.neurips.cc/paper_files/paper/2019/hash/254ed7d2de3b23ab10936522dd547b78-Abstract.html\n\nLiu, Ting and Zhou, Isolation Forest, ICDM 2008, https://doi.org/10.1109/ICDM.2008.17\n')
    outline='''# Session 7 fifteen-minute presentation outline

1. 0:00-1:15 Research question and Session 6 anchors. Show the original four-method validation table, including the class-weight winner.
2. 1:15-3:00 Motivation: semantic repair burden and class-frequency drift. Separate validity from realistic joint distributions.
3. 3:00-5:00 Improvement: log coordinates and training-only class-wise IF ranking. Show the 2x2 design and same-pool random controls.
4. 5:00-6:30 Data boundaries: fixed A transform, full quotas, original conditional-offset fix, no label reassignment; freeze all models before held-out reads.
5. 6:30-9:30 Main tables: all eight methods, validation and test mean/SD across RF seeds. Report Log IF5 whether it improves or deteriorates.
6. 9:30-11:15 Ablations and Worms hits/support. Distinguish rank effects, representation effects and three RF seeds from GAN replications.
7. 11:15-12:45 Quality, diversity and cost. IF score is a selection diagnostic; show independent distribution measures.
8. 12:45-14:15 Limitations: one generator seed, previously inspected validation, label conflicts/duplicates, public-benchmark test and downstream environment sensitivity.
9. 14:15-15:00 Conclusion and handoff. What improved, what did not, what would need confirmation with new GAN seeds/folds.
'''
    (docs/'PRESENTATION_15MIN.md').write_text(outline)
    manifest=[]
    roots=['log_model','raw_pool','log_pool','raw_random','raw_IF','log_random','log_IF','rf','predictions','a_cache']
    paths=[p for name in roots for p in (LOCAL/name).rglob('*') if p.is_file()]
    paths += [LOCAL/name for name in ['log_training.log','raw_pool.log','log_pool.log','rf_fit.log','quality.log','final_evaluation.log'] if (LOCAL/name).exists()]
    for p in sorted(paths):
        if p.is_file():
            manifest.append({'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p)})
    pd.DataFrame(manifest).to_csv(RESULTS/'delivery_manifest.csv',index=False)
    pd.DataFrame(manifest).to_csv(LOCAL/'DELIVERY_MANIFEST.csv',index=False)
    save_json(RESULTS/'execution_status.json',{'methods':8,'rf_seeds':CFG['rf_seeds'],'planned_runs_per_split':24,'recorded_run_rows':len(runs),'new_gan_epochs':json.loads((RESULTS/'log_training.json').read_text())['epochs_completed'],'generator_seeds_per_representation':1,'all_planned_arms_reported':True,'official_test_used_for_selection':False,'manifest_entries':len(manifest)})
    print(summary[['split','method','Macro F1','Target Four Mean F1']].to_string(index=False))

if __name__=='__main__': main()
