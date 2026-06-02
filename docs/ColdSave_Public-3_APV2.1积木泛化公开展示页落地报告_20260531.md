# Public-3 APV2.1 积木泛化公开展示页落地报告

日期: 2026-05-31

## 1. 本轮解决的问题

Public-3 把 P1-L-2 到 P1-L-6 串成了一份面向路人的公开展示页。它不是继续做新的 AP 行为实验, 而是把已经通过的证据讲清楚:

- APV2.1 在做什么;
- 为什么要先教“积木”;
- 它究竟学过什么;
- 哪些完整组合没有直接教过;
- bot 最终内部提交了什么;
- 中间有哪些拟人细节;
- 为什么这能算受控课程泛化雏形;
- 为什么这还不是开放世界强语言能力或最终 AGI 证明。

这轮的核心价值是把 P1-L 系列从工程测试报告变成“路人能看懂、研究者也能审查”的故事线。

## 2. 文件变更

### 2.1 新增冷保存设计

- `docs/ColdSave_Public-3_APV2.1积木泛化公开展示页设计_20260531.md`
- `docs/ColdSave_Public-3_APV2.1积木泛化公开展示页自审修正_20260531.md`

设计和自审中明确:

- Public-3 是只读报告, `cognition_feedback = none`;
- 不写回 AP runtime、状态池、记忆、行动器、教师系统或 planner;
- 必须面向小白解释, 但不能宣传化夸大;
- 必须保留研究边界;
- 必须说明 LLM/教师不是 AP core, 不能代写答案;
- 必须说明当前证据是受控课程泛化, 不是开放世界强泛化。

### 2.2 新增展示页生成器

- `experiments/public3_apv21_learning_generalization_showcase.py`
- `scripts/run_public3_apv21_learning_generalization_showcase.py`

读取源:

- P1-L-2: `experiments/p1l2_building_block_generalization/p1l2_building_block_generalization_latest.json`
- P1-L-3: `experiments/p1l3_multi_building_block_generalization/p1l3_multi_building_block_generalization_latest.json`
- P1-L-4: `experiments/p1l4_noisy_multimodal_generalization/p1l4_noisy_multimodal_generalization_latest.json`
- P1-L-5: `experiments/p1l5_long_random_generalization/p1l5_long_random_generalization_latest.json`
- P1-L-6: `experiments/p1l6_llm_judge_multiseed_stability/p1l6_llm_judge_multiseed_stability_latest.json`

生成:

- JSON;
- HTML;
- Markdown;
- SVG 时间线;
- 1280x720 PNG 摘要图。

### 2.3 新增测试

- `tests/test_public3_apv21_learning_generalization_showcase.py`

覆盖:

- P1-L-2 到 P1-L-6 源产物全部 passed;
- Public-3 只读且 `cognition_feedback = none`;
- 学习阶梯恰好包含 P1-L-2/3/4/5/6;
- 关键指标正确: `黄色苹果`, 4 个复杂组合, `39 trial / 635 tick`, `117 trial / 1.0 一致率`;
- P1-L-6 聚合指标正确: 117 trial, 1920 tick, exact 81 / near 18 / wrong 18, 一致率 1.0;
- 页面包含小白解释、研究解释、证明了什么、没证明什么、不是 Transformer、不是纯规则系统、LLM 没有代写、受控课程;
- bot 最终内部提交可见;
- 产物存在、无 key、无乱码;
- PNG 为 1280x720 RGB。

## 3. 最终核心结果

Public-3 runner 输出:

```json
{
  "passed": true,
  "html_path": "H:\\AP原型实验第二期\\APV2.1版本原型测试\\experiments\\public3_apv21_learning_generalization_showcase\\APV21_Public3_learning_generalization_showcase.html",
  "markdown_path": "H:\\AP原型实验第二期\\APV2.1版本原型测试\\experiments\\public3_apv21_learning_generalization_showcase\\APV21_Public3_learning_generalization_showcase.md",
  "timeline_svg_path": "H:\\AP原型实验第二期\\APV2.1版本原型测试\\experiments\\public3_apv21_learning_generalization_showcase\\public3_learning_timeline.svg",
  "summary_png_path": "H:\\AP原型实验第二期\\APV2.1版本原型测试\\experiments\\public3_apv21_learning_generalization_showcase\\APV21_Public3_summary.png"
}
```

关键卡片:

| 指标 | 数值 | 说明 |
|---|---:|---|
| 已教积木 | 13 | 颜色 / 物体 / 位置 / 顺序 / 写作节奏 |
| 第一个未见组合 | 黄色苹果 | P1-L-2 |
| 复杂组合 | 4 | P1-L-3 多 episode |
| 长程随机 | 39 trial / 635 tick | P1-L-5 |
| 多 seed 稳定 | 117 trial / 1.0 一致率 | P1-L-6 |

P1-L-6 聚合:

| 指标 | 结果 |
|---|---:|
| trial / 内部提交 | 117 |
| aggregate tick | 1920 |
| estimated seconds | 192.0 |
| exact | 81 |
| near | 18 |
| wrong | 18 |
| reference agreement rate | 1.0 |

## 4. 页面叙事结构

Public-3 用五级证据链讲清楚 APV2.1 的学习过程:

1. **P1-L-2 单个未见组合**
   - 教: 黄色、苹果、颜色在物体前、写完回读再提交;
   - 未直接教: 黄色苹果;
   - bot 内部提交: `黄色苹果`;
   - 重点: 后继从颜色积木切换到物体积木, 写完回读后提交。

2. **P1-L-3 多积木复杂组合**
   - 教: 红/蓝/绿/黄, 苹果/杯子/小球/香蕉, 左/右位置;
   - 未直接教: `红色苹果`, `蓝色杯子在右边`, `绿色小球在左边`, `黄色香蕉在右边`;
   - bot 内部提交全部 exact;
   - 重点: 多 episode、多来源切换、多 tick 写作。

3. **P1-L-4 错例/近似/干扰/多任务**
   - 错例: `蓝色苹果` -> punishment -> retry `红色苹果`;
   - near: `在右边蓝色杯子` 对 `蓝色杯子在右边` 得到部分奖励;
   - 重点: 像孩子一样, 不只看“全对/全错”, 而是能被反馈塑形。

4. **P1-L-5 长程随机压力测试**
   - 30 episode;
   - 39 trial / 内部提交;
   - 635 tick, 约 63.5 秒;
   - exact 27 / near 6 / wrong 6;
   - retry 改善率 1.0。

5. **P1-L-6 多 seed 稳定与事后裁判**
   - 3 个 seed;
   - 117 次内部提交;
   - 1920 tick, 约 192 秒;
   - exact 81 / near 18 / wrong 18;
   - fake teacher vs reference judge 一致率 1.0;
   - 裁判只在 AP commit 后评价, 不参与生成。

## 5. 面向小白的核心说法

可以这样讲:

> 这套实验像是在教一个孩子。我们不是把“黄色苹果”“蓝色杯子在右边”这些完整答案背给它, 而是先教它黄色、苹果、蓝色、杯子、在右边、写完要回读再提交这些小积木。然后测试时不给完整答案, 看它能不能自己把积木搭起来。它会写、会停、会回读、会提交; 有时会说得不标准, 有时会答错, 但答错后能被惩罚纠正, 意思接近时能得到部分奖励。最后换 3 套随机题, 117 次内部提交仍然稳定, 说明这不是单个漂亮样本。

## 6. 研究版核心说法

可以这样讲:

> P1-L-2 到 P1-L-6 形成了 APV2.1 受控课程泛化与反馈塑形的证据链。完整目标不作为教学样本进入课程, 教师不能把目标写进 action params, AP 输出必须经过 ActionConsequencePlanner 与 TextActionActuator 的多 tick 行动闭环。P1-L-4 引入错例、near、干扰和多任务; P1-L-5 扩展到长程随机; P1-L-6 扩展到多 seed 与 post-output judge 一致性。该证据支持“受控课程下的组合泛化雏形与拟人行动反馈闭环”, 不支持“开放世界强语言能力已经完成”的过度结论。

## 7. 明确边界

Public-3 明确列出:

- 不是开放世界通用智能证明;
- 不是证明 AP 已经全面超过 Transformer/LLM;
- 不是证明 AP 已经摆脱所有先天规则和工程脚手架;
- 不是传统 NLP benchmark 同尺度性能比较;
- 内部 commit trace 不是外部网络发送;
- 内部行动 drive 不等同于真实 OS 控制;
- reference judge 是协议审计, 不是强外部语义智能;
- 真实 LLM judge 默认关闭。

## 8. 验收结果

### 8.1 Public-3 单测

命令:

```powershell
python -m pytest -q tests\test_public3_apv21_learning_generalization_showcase.py
```

结果:

```text
8 passed, 1 warning
```

### 8.2 P1-L-2 到 P1-L-6 + Public-2/3 关键回归

命令:

```powershell
python -m pytest -q tests\test_p1l2_building_block_generalization.py tests\test_p1l3_multi_building_block_generalization.py tests\test_p1l4_noisy_multimodal_generalization.py tests\test_p1l5_long_random_generalization.py tests\test_p1l6_llm_judge_multiseed_stability.py tests\test_public2_apv21_humanlike_evidence_showcase.py tests\test_public3_apv21_learning_generalization_showcase.py
```

结果:

```text
46 passed, 1 warning
```

warning 仍来自旧参考代码 `legacy_apv2\sensors\hearing_sensor_v1.py` 的 `audioop` Python 3.13 弃用提醒, 与本轮无关。

### 8.3 产物扫描

已检查:

- 无 `sk-`;
- 未发现用户给过的 key 前缀;
- 无 `BAD_ENCODING_MARKERS`;
- PNG 为 `1280x720`、RGB。

## 9. 产物位置

生成目录:

- `experiments/public3_apv21_learning_generalization_showcase/`

主要产物:

- `experiments/public3_apv21_learning_generalization_showcase/public3_apv21_learning_generalization_latest.json`
- `experiments/public3_apv21_learning_generalization_showcase/APV21_Public3_learning_generalization_showcase.html`
- `experiments/public3_apv21_learning_generalization_showcase/APV21_Public3_learning_generalization_showcase.md`
- `experiments/public3_apv21_learning_generalization_showcase/public3_learning_timeline.svg`
- `experiments/public3_apv21_learning_generalization_showcase/APV21_Public3_summary.png`

## 10. 下一步建议

下一步有两条都很自然:

1. **Public-4 总入口**
   - 把 Public-2 的拟人认知证据和 Public-3 的积木泛化证据合并成一个总入口;
   - 面向路人和评审, 形成“APV2.1 当前证据总览”。

2. **P1-L-7 少量真实 LLM 事后裁判抽样**
   - 保持 LLM 不参与生成;
   - 只对 P1-L-6 的 committed outputs 做抽样批改;
   - 对比 qwen3-32b / gpt-5-mini 的 judge 稳定性;
   - 作为 Public-3 的外部裁判附录。

