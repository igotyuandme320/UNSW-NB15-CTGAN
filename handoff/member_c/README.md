# Member B - Member C 全配额交接（v2）

[下载 v2 Release](https://github.com/igotyuandme320/UNSW-NB15-CTGAN/releases/tag/member-c-handoff-v2) · [直接阅读交接 PDF](../../output/pdf/Member_B_to_Member_C_CTGAN_v2.pdf) · [完整中文报告](../../docs/RESULTS_CN.md)

**使用本版全配额结果；v1 已归档，不再作为正确条件采样的 CTGAN 对照。** 模型仍为原 50 epochs 联合模型，修正条件向量偏移后从 seed 42 重新生成四类，最终全部补足。

| attack_cat | Original | Synthetic | Augmented |
|---|---|---|---|
| Analysis | 1577 | 1577 | 3154 |
| Backdoor | 1403 | 1403 | 2806 |
| Shellcode | 904 | 904 | 1808 |
| Worms | 108 | 108 | 216 |

合成表 **3,992 × 44**；增强训练表 **144,166 × 44**。其余六类数量不变，原始训练 CSV 的全部字节保留为前缀。42 个输入特征加 attack_cat 与 label；label 由实际 attack_cat 派生。

## 实测结果（%）

| Method | Accuracy | Macro F1 | Target Four Mean F1 |
|---|---|---|---|
| Original | 82.295902 | 55.645812 | 29.179935 |
| Class Weight | 79.278869 | 57.302570 | 29.741391 |
| SMOTENC | 81.257998 | 55.020304 | 28.416104 |
| CTGAN | 82.506327 | 56.715702 | 31.940328 |

Worms 命中 **3/22**。四目标类平均 F1 与十类 Macro-F1 分开报告；Class Weight 仍是十类 Macro-F1 最高的方法。原始三组基线已用 A 的逐行预测核验。不能把单次结果理解为稳定提升。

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
