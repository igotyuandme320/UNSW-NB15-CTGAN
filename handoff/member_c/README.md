# Member B → Member C 结果交接

[下载交接 Release](https://github.com/igotyuandme320/UNSW-NB15-CTGAN/releases/tag/member-c-handoff-v1) · [中文实测报告](../../docs/RESULTS_CN.md) · [四方法对照 CSV](../../results/four_method_comparison.csv)

本交接对应 2026-12-11 的单种子正式实验，交接日期为 2026-12-12。正式 CTGAN 使用全部 140,174 行训练集，seed=42、batch_size=500、pac=10，完成 50 epochs。官方测试集及其去重版本没有参与训练、生成、筛选或评估。

**这是配额未全部达到的实测结果。** 请在汇报中保留这个条件，不要写成 3,992 行全部生成成功，也不要据此声称同配额 CTGAN 优于 SMOTENC。

| 类别 | 新增实收 | 原定新增 | 增强后数量 | 缺额 |
|---|---:|---:|---:|---:|
| Analysis | 1,577 | 1,577 | 3,154 | 0 |
| Backdoor | 1,403 | 1,403 | 2,806 | 0 |
| Shellcode | 346 | 904 | 1,250 | 558 |
| Worms | 18 | 108 | 126 | 90 |
| 合计 | **3,344** | **3,992** | 四类合计 7,336 | **648** |

完整增强训练集为 **143,518 × 44**，其余六类不变。所有接收行都按模型实际输出的 `attack_cat` 确认；补采上限没有提高，没有复制训练行或修改其他类别标签补齐。

## C 可以直接使用的内容

Release 的 `UNSW-NB15-CTGAN-Member-C.zip` 包含以下文件，以及代码、依赖锁、配置、英文方法、中文结果和全部汇总表：

| 包内路径 | 接口 |
|---|---|
| `payload/ctgan_synthetic.csv` | 3,344 × 44，A 的原列名和列序；含 42 特征、attack_cat、label |
| `payload/ctgan_before_repair.csv` | 最终接受样本的逐行修复前对应表，用于解释后处理 |
| `payload/predictions.csv` | 35,167 行，validation_row 从 0 开始，Actual、Predicted；不含真实流量特征 |
| `results/four_method_comparison.csv` | 四方法统一指标，分数保留未舍入小数 |
| `results/per_class_comparison.csv` | 十类 Precision、Recall、F1、support、hits |
| `results/ctgan/confusion_matrix.csv` | 十类混淆矩阵，行是真值、列是预测 |
| `results/ctgan_deltas.csv` | 未舍入 Macro-F1 的百分点差 |
| `results/target_class_deltas.csv` | 四目标类相对三组基线的得失 |
| `results/quality*.csv` | 修复前后、SMOTENC 对照、包数/字节分位数及类别频率 |
| `results/sampling.json` | 每类候选、实际标签命中、修复/拒绝、实收、缺额和补采上限 |
| `handoff_summary.json` | 实际数量、原始输入 SHA-256、44 列顺序、RF 参数及来源提交 |
| `MANIFEST.csv` | 包内每个文件的相对路径、大小和 SHA-256（不含清单自身） |

Release 另附 `SHA256SUMS` 验证整个 ZIP。仓库内的 `package_manifest.csv`、`release.json` 分别记录文件清单和 Release 资产哈希。

按既定排除规则，真实训练/验证行、完整增强训练表、模型、原始 ZIP 和环境不上传。C 使用已持有的 A 原包和合成表，即可在本地重建增强集；重建后的文件 SHA-256 也会核对。

## 下载并复核，不重训 GAN

需要当前私有仓库的访问权限、GitHub CLI、uv 和 A 的原包。从一个新目录执行：

```bash
gh repo clone igotyuandme320/UNSW-NB15-CTGAN
cd UNSW-NB15-CTGAN
gh release download member-c-handoff-v1 --dir local/member_c_handoff --pattern 'UNSW-NB15-CTGAN-Member-C.zip' --pattern SHA256SUMS
(cd local/member_c_handoff && shasum -a 256 -c SHA256SUMS)
uv venv --python 3.12 .venv-eval
uv pip install --python .venv-eval/bin/python --index-url https://pypi.tuna.tsinghua.edu.cn/simple -r requirements-eval.lock
.venv-eval/bin/python src/member_c_handoff.py verify
.venv-eval/bin/python src/member_c_handoff.py evaluate --archive /path/to/GAN_NIDS_Member_A.zip
```

评估入口只需 scikit-learn 等下游依赖，不需要 PyTorch 或 CTGAN。A 已解压到 `local/member_a/` 时可省略 `--archive`。原始四个输入文件必须通过包中记录的 SHA-256 校验。脚本不会提取官方测试集。

它将重建 `local/member_c_evaluation/train_ctgan.csv`，保留 A 原训练 CSV 的完整字节前缀，复用 A 的预处理器并断言 194 列，再以相同 RF 参数拟合和预测。输出保存在 `local/member_c_evaluation/`，不覆盖 B 的原始实验结果。

## 汇报中应保留的结果

| 方法 | Accuracy | 十类 Macro-F1 | 四目标类平均 F1 |
|---|---:|---:|---:|
| Original | 82.2959% | 55.6458% | 29.1799% |
| Class Weight | 79.2789% | 57.3026% | 29.7414% |
| SMOTENC | 81.2580% | 55.0203% | 28.4161% |
| CTGAN（实际缺额增强） | 82.4694% | 55.9294% | 29.3473% |

CTGAN 的 Macro-F1 相对 Original、Class Weight、SMOTENC 分别为 +0.2836、−1.3732、+0.9091 个百分点。Class Weight 的 Macro-F1 仍最高。Worms 命中 **2/22**；样本很少，不能夸大变化。

生成条件忠实度较低，接受的原始输出有大量语义越界，需要后处理。训练和验证组内的重复及标签冲突保持原样；两者的 42 特征精确交集为 0。单种子、后处理和实际增强量不同均限制结论，详见原始报告。

`evaluation_check.json` 是交接验收记录，重建表的哈希与 35,167 行预测均与原始实测结果核对；其中新记录的 RF 耗时只是复核耗时，不替换 B 的正式计时。
