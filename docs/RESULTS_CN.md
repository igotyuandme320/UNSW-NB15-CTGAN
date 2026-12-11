# CTGAN 对照实验实测摘要

**配额状态：完成。** 实收 3992 行，目标 3992 行，缺额 0 行；增强训练表实际为 144166 × 44。各类“实收/目标”：Analysis 1577/1577, Backdoor 1403/1403, Shellcode 904/904, Worms 108/108。四个目标类的新增数量已与 SMOTENC 一致。没有改写生成类别或复制训练行补齐。

## v2 采样修正与保留记录

v1 已被本版替代，汇总保存在 `archive/v1/`，原 Release `member-c-handoff-v1` 保持不变。定位发现 CTGAN 0.12.1 的命名条件采样函数读取了全零的矩阵偏移数组；本模型 attack_cat 条件块实际从 161 开始，v1 却激活了 proto 条件区。训练函数使用的是正确条件偏移，因此保留原 50 epochs 模型及其权重，增加仅作用于采样的偏移适配器，再从 seed 42 重新生成四类。没有修改任何生成类别。回归测试复现原错误，并验证修正及训练条件不变。

修正后初始 Worms 20,000 候选仍只得到 69 行；为完成本次补全要求，最终采样前将最低候选上限固定为 100,000。调整依据仅为生成标签命中数，模型、种子、质检和 RF 均未根据验证分数选择。初次修正上限下的诊断输出保存在本地；最终协议和条件向量证据见 `sampling_protocol_v2.json`、`conditioning_audit.json`。

正式模型已完成 50 epochs，使用全部 140,174 行训练数据。2 epochs、1,000 行的试跑独立保存，不计入正式结果。CTGAN 十类 Macro-F1 为 **56.7157%**，Accuracy 为 **82.5063%**；四个目标类的等权平均 F1 为 **31.9403%**。

相对 Original，十类 Macro-F1 提高 1.0699 个百分点。 相对 Class Weight，十类 Macro-F1 下降 0.5869 个百分点。 相对 SMOTENC，十类 Macro-F1 提高 1.6954 个百分点。 差值由未舍入分数计算，完整值保存在 CSV。本轮只有一个随机种子和一套固定配置，不能据此断言稳定提升或方法优劣。

## 四方法统一评估（%）

| Method | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Macro FPR | Target Four Mean F1 |
|---|---|---|---|---|---|---|---|
| Original | 82.295902 | 63.959900 | 53.777385 | 55.645812 | 80.749256 | 2.160678 | 29.179935 |
| Class Weight | 79.278869 | 60.986078 | 57.890650 | 57.302570 | 80.716053 | 2.342464 | 29.741391 |
| SMOTENC | 81.257998 | 58.534215 | 55.931310 | 55.020304 | 80.399705 | 2.228829 | 28.416104 |
| CTGAN | 82.506327 | 66.071658 | 54.713320 | 56.715702 | 80.829679 | 2.137765 | 31.940328 |

| method | training_rows | generated_rows | quota_status |
|---|---|---|---|
| Original | 140174 | 0 | not_applicable |
| Class Weight | 140174 | 0 | not_applicable |
| SMOTENC | 144166 | 3992 | complete |
| CTGAN | 144166 | 3992 | complete |

三组基线均已从 A 保存的 35,167 行预测重算，并核对原始行序、摘要、按类指标、混淆矩阵和 comparison 表。Original / Class Weight / SMOTENC 的 Macro-F1 四舍五入分别为 55.65% / 57.30% / 55.02%。

## 四个目标类的得失

- **Analysis**：Precision 62.9213%，Recall 13.2388%，F1 21.8750%；命中 56/423。对 Original 的 F1 +0.1274 pp；对 Class Weight 的 F1 +4.9654 pp；对 SMOTENC 的 F1 -0.5454 pp。
- **Backdoor**：Precision 25.2577%，Recall 14.2857%，F1 18.2495%；命中 49/343。对 Original 的 F1 +0.9383 pp；对 Class Weight 的 F1 +4.9551 pp；对 SMOTENC 的 F1 +4.9371 pp。
- **Shellcode**：Precision 68.8889%，Recall 67.6856%，F1 68.2819%；命中 155/229。对 Original 的 F1 +3.5242 pp；对 Class Weight 的 F1 +5.3269 pp；对 SMOTENC 的 F1 +3.2536 pp。
- **Worms**：Precision 33.3333%，Recall 13.6364%，F1 19.3548%；命中 3/22。对 Original 的 F1 +6.4516 pp；对 Class Weight 的 F1 -6.4516 pp；对 SMOTENC 的 F1 +6.4516 pp。

Worms 验证支持数仅 22，一个命中就改变 Recall 约 4.55 个百分点。F1 同时受误报和漏报影响，不能仅按 Recall 判断增强价值。

## 样本质量与分布

实际条件标签命中率为 Analysis 9.2778%, Backdoor 11.3143%, Shellcode 2.1091%, Worms 0.3688%。最终接受样本中，原始输出有 96.4930% 存在字段语义越界并需修复。清理后合法性检查通过，并不代表原始生成质量良好。分布偏移和大量后处理仍限制样本代表性，单次实验不能把分数变化归因于某一个质量因素。

四类分别条件采样，按实际返回的 attack_cat 接收，未改写其他类别以凑配额。各类实收/目标为 Analysis 1577/1577, Backdoor 1403/1403, Shellcode 904/904, Worms 108/108，共 3992 行；增强表 144166 × 44，原训练 CSV 字节完整保留为前缀，再追加合成行。`results/sampling.json` 记录候选、命中、修复、拒绝、剩余有效候选和上限。

同一套质检对比两种生成方法，整数容差为 1e-6。CTGAN 处理前表与最终接受样本逐行对应；全部候选另外保存在本地。SMOTENC 的处理后统计仅用于说明相同修复规则的效果，A 的基线模型与分数保持原样。数值型标志按训练词表处理，is_ftp_login 中的 2、4 被保留，不强制视为二值。

| method | stage | attack_cat | rows | nonfinite_numeric_rows | illegal_category_rows | negative_packet_byte_rows | noninteger_rows | synthetic_duplicate_excess | real_training_exact_match_fraction |
|---|---|---|---|---|---|---|---|---|---|
| CTGAN | all_label_matched_candidates_before_repair | Analysis | 1670 | 0 | 0 | 679 | 0 | 0 | 0.000000 |
| CTGAN | all_label_matched_candidates_before_repair | Backdoor | 1584 | 0 | 0 | 546 | 0 | 0 | 0.000000 |
| CTGAN | all_label_matched_candidates_before_repair | Shellcode | 928 | 0 | 0 | 135 | 0 | 0 | 0.000000 |
| CTGAN | all_label_matched_candidates_before_repair | Worms | 118 | 0 | 0 | 13 | 0 | 0 | 0.000000 |
| CTGAN | before_repair_paired_to_accepted | Analysis | 1577 | 0 | 0 | 647 | 0 | 0 | 0.000000 |
| CTGAN | before_repair_paired_to_accepted | Backdoor | 1403 | 0 | 0 | 480 | 0 | 0 | 0.000000 |
| CTGAN | before_repair_paired_to_accepted | Shellcode | 904 | 0 | 0 | 128 | 0 | 0 | 0.000000 |
| CTGAN | before_repair_paired_to_accepted | Worms | 108 | 0 | 0 | 11 | 0 | 0 | 0.000000 |
| CTGAN | after_repair_evaluated | Analysis | 1577 | 0 | 0 | 0 | 0 | 0 | 0.000000 |
| CTGAN | after_repair_evaluated | Backdoor | 1403 | 0 | 0 | 0 | 0 | 0 | 0.000000 |
| CTGAN | after_repair_evaluated | Shellcode | 904 | 0 | 0 | 0 | 0 | 0 | 0.000000 |
| CTGAN | after_repair_evaluated | Worms | 108 | 0 | 0 | 0 | 0 | 0 | 0.000000 |
| SMOTENC | original_evaluated_by_A | Analysis | 1577 | 0 | 0 | 0 | 1112 | 188 | 0.000000 |
| SMOTENC | original_evaluated_by_A | Backdoor | 1403 | 0 | 0 | 0 | 1062 | 110 | 0.000000 |
| SMOTENC | original_evaluated_by_A | Shellcode | 904 | 0 | 0 | 0 | 880 | 5 | 0.000000 |
| SMOTENC | original_evaluated_by_A | Worms | 108 | 0 | 0 | 0 | 106 | 0 | 0.000000 |
| SMOTENC | audit_only_same_repairs_not_evaluated | Analysis | 1577 | 0 | 0 | 0 | 0 | 365 | 0.000000 |
| SMOTENC | audit_only_same_repairs_not_evaluated | Backdoor | 1403 | 0 | 0 | 0 | 0 | 270 | 0.000000 |
| SMOTENC | audit_only_same_repairs_not_evaluated | Shellcode | 904 | 0 | 0 | 0 | 0 | 10 | 0.000000 |
| SMOTENC | audit_only_same_repairs_not_evaluated | Worms | 108 | 0 | 0 | 0 | 0 | 1 | 0.000000 |

包数和字节数中位数如下；完整分位数在 `quality_quantiles.csv`：

| attack_cat | feature | CTGAN after | Real training | SMOTENC original |
|---|---|---|---|---|
| Analysis | dbytes | 237.000000 | 0.000000 | 0.000000 |
| Analysis | dpkts | 0.000000 | 0.000000 | 0.000000 |
| Analysis | sbytes | 343.000000 | 200.000000 | 200.000000 |
| Analysis | spkts | 7.000000 | 2.000000 | 2.000000 |
| Backdoor | dbytes | 285.000000 | 0.000000 | 0.000000 |
| Backdoor | dpkts | 0.000000 | 0.000000 | 0.000000 |
| Backdoor | sbytes | 388.000000 | 200.000000 | 200.000000 |
| Backdoor | spkts | 6.000000 | 2.000000 | 2.000000 |
| Shellcode | dbytes | 514.500000 | 0.000000 | 268.000000 |
| Shellcode | dpkts | 9.000000 | 0.000000 | 6.000000 |
| Shellcode | sbytes | 646.000000 | 536.000000 | 575.252684 |
| Shellcode | spkts | 13.000000 | 2.000000 | 10.000000 |
| Worms | dbytes | 515.000000 | 268.000000 | 284.254695 |
| Worms | dpkts | 8.000000 | 6.000000 | 6.378016 |
| Worms | sbytes | 682.000000 | 1302.000000 | 1299.193413 |
| Worms | spkts | 8.500000 | 10.000000 | 10.000000 |

协议、服务、状态与同类真实训练数据的总变差距离如下（0 表示相同频率，1 表示没有重叠）；完整频率在 `quality_frequencies.csv`：

| method | attack_cat | feature | total_variation_distance |
|---|---|---|---|
| CTGAN after | Analysis | proto | 0.376665 |
| SMOTENC original | Analysis | proto | 0.254914 |
| CTGAN after | Analysis | service | 0.214965 |
| SMOTENC original | Analysis | service | 0.006975 |
| CTGAN after | Analysis | state | 0.205453 |
| SMOTENC original | Analysis | state | 0.012048 |
| CTGAN after | Backdoor | proto | 0.503207 |
| SMOTENC original | Backdoor | proto | 0.249465 |
| CTGAN after | Backdoor | service | 0.087669 |
| SMOTENC original | Backdoor | service | 0.018532 |
| CTGAN after | Backdoor | state | 0.285816 |
| SMOTENC original | Backdoor | state | 0.019957 |
| CTGAN after | Shellcode | proto | 0.420354 |
| SMOTENC original | Shellcode | proto | 0.029867 |
| CTGAN after | Shellcode | service | 0.220133 |
| SMOTENC original | Shellcode | service | 0.000000 |
| CTGAN after | Shellcode | state | 0.373894 |
| SMOTENC original | Shellcode | state | 0.029867 |
| CTGAN after | Worms | proto | 0.120370 |
| SMOTENC original | Worms | proto | 0.037037 |
| CTGAN after | Worms | service | 0.787037 |
| SMOTENC original | Worms | service | 0.027778 |
| CTGAN after | Worms | state | 0.194444 |
| SMOTENC original | Worms | state | 0.037037 |

语义合法和没有完全重复并不能证明联合流量关系真实；后处理也会改变分布。质量表可用于解释生成数据的偏移，不能单独建立指标变化的因果关系。

## 运行边界与交付

训练与验证的 42 特征完全相同行交集为 0；两份原 CSV SHA-256 均正确。训练集中保留 1400 个标签冲突特征组（24141 行），验证集保留 372 个（6387 行）。相同输入而标签不同，限制了仅按特征分类的可辨识性。本轮未清理这些冲突或组内重复。

验证数据没有参与模型选择、生成或样本筛选；官方测试集及其去重版本均未提取和使用。MPS 内核的跨设备/版本数值一致性没有保证。GAN、采样、质检、RF 训练和预测分别计时，见 `timings.json`。

Git 只提交代码、配置、文档、汇总表和哈希清单。模型、逐行预测、合成表、增强训练表和完整日志保存在 `local/`，路径、大小及 SHA-256 见 `local/DELIVERY_MANIFEST.csv`（仓库副本为 `results/delivery_manifest.csv`）。复跑：`bash run.sh /path/to/GAN_NIDS_Member_A.zip`。
