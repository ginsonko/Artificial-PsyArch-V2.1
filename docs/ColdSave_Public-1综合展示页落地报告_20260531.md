# ColdSave: Public-1 综合展示页落地报告

日期: 2026-05-31

## 1. 本轮完成

Public-1 已落地为 APV2.1 的公开综合展示入口。它读取 LongRun-2/3/4 已通过的证据, 生成一个面向小白、朋友、评论区读者和评审的证据展板。

本轮没有新增 AP 认知规则, 没有修改 runtime, 没有把展示结论写回 AP。展示层固定:

```text
cognition_feedback = none
```

## 2. 设计与自审冷保存

- `docs/ColdSave_Public-1综合展示页设计_20260531.md`
- `docs/ColdSave_Public-1综合展示页自审修正_20260531.md`

关键自审约束:

1. 第一屏要直接给证据指标, 不能空泛营销化。
2. 必须明确“不是最终开放世界通用智能证明”。
3. 必须承认当前原型仍有先天规则和工程脚手架。
4. 必须说明内部行动节点 drive 不是真实 OS/鼠标键盘外部执行。
5. 必须说明真实 PostgreSQL 未配置时是环境边界, Recording persistence 已验证契约和 warm-load 语义。

## 3. 代码落地

新增:

- `experiments/public1_evidence_showcase.py`
- `scripts/run_public1_evidence_showcase.py`
- `tests/test_public1_evidence_showcase.py`

修改:

- `docs/APV2.1实验总表_20260530.md`
  - 增加 Public-1 综合展示入口。

## 4. 正式产物

默认正式产物:

- `experiments/public1_evidence_showcase/public1_evidence_showcase_latest.json`
- `experiments/public1_evidence_showcase/APV21_Public1_evidence_showcase.html`
- `experiments/public1_evidence_showcase/APV21_Public1_evidence_showcase.md`
- `experiments/public1_evidence_showcase/APV21_Public1_summary.png`

## 5. 实际结果

正式脚本:

```text
python scripts\run_public1_evidence_showcase.py
```

结果:

```json
{
  "passed": true,
  "json_path": "experiments\\public1_evidence_showcase\\public1_evidence_showcase_latest.json",
  "html_path": "experiments\\public1_evidence_showcase\\APV21_Public1_evidence_showcase.html",
  "markdown_path": "experiments\\public1_evidence_showcase\\APV21_Public1_evidence_showcase.md",
  "summary_png_path": "experiments\\public1_evidence_showcase\\APV21_Public1_summary.png"
}
```

关键指标:

```text
LongRun-2 综合能力代表项: 5 / 5
LongRun-3 连续拟人时间: 1200 tick / 120.0s
LongRun-3 平均异常抢占增益: 0.6
LongRun-4 持久化一致性: 12 / 12
source_passed: longrun2=True, longrun3=True, longrun4=True
```

产物大小:

```text
public1_evidence_showcase_latest.json: 9094 bytes
APV21_Public1_evidence_showcase.html: 19153 bytes
APV21_Public1_evidence_showcase.md: 3786 bytes
APV21_Public1_summary.png: 96246 bytes
```

## 6. 页面内容

Public-1 页面包含:

- AP 是什么的小白解释。
- AP 的哲学解释。
- AP 和 Transformer 的关系。
- AP 是否纯规则系统的回答。
- AP 泛化能力的边界。
- 低算力原因解释。
- LongRun-2/3/4 三组核心证据。
- 证明了什么。
- 没证明什么。
- 诚实边界。

必须出现的关键文本已由测试验收:

- `cognition_feedback = none`
- `C* virtual energy = 预测强烈度/把握, 不是发生次数`
- `不是最终开放世界通用智能证明`
- `内部行动节点 drive`
- `当前原型仍有先天规则和工程脚手架`
- `真实 PostgreSQL`
- `小白解释`
- `哲学解释`
- `证明了什么`
- `没证明什么`

## 7. 哲学解释

Public-1 的意义不是增加新能力, 而是把证据变成可沟通的形态。

AP 当前最难让路人理解的地方在于: 它不是常见的“输入 prompt -> 输出答案”的模型, 而是持续 tick 的认知闭环。只有把预测、注意、短期记忆、打断恢复、行动倾向和持久化放在同一个页面里, 读者才能意识到它的评价方式不应该完全套用普通文本生成模型。

Public-1 也明确保留边界, 这很重要。好的公开材料不是把系统吹成已经无所不能, 而是让别人知道:

- 已经证明了哪些闭环。
- 证据来自哪些实验。
- 没证明什么。
- 下一步还要补什么。

## 8. 小白解释

如果给完全不了解 AP 的人看, 可以这样说:

AP 不是一个只会“答题”的 AI。它更像一个白箱小心智: 每 0.1 秒左右接收一次输入, 把眼前发生的东西放进“当前状态”, 再根据过去经验预测接下来可能发生什么。它会注意异常, 会回想刚刚发生的事, 被打断后能恢复思路, 看到压力相关的东西会产生躲避倾向, 保存经验后还能重新加载一部分记忆再想起来。

Public-1 就是把这些证据放在一张能看懂的展板上。

## 9. 验收

编译:

```text
python -m py_compile experiments\public1_evidence_showcase.py scripts\run_public1_evidence_showcase.py
```

结果:

```text
通过, 无编译错误。
```

Public-1 专项:

```text
python -m pytest tests\test_public1_evidence_showcase.py -q
```

结果:

```text
4 passed
```

相邻回归:

```text
python -m pytest tests\test_public1_evidence_showcase.py tests\test_longrun2_integrated_evidence.py tests\test_longrun3_long_episode_dashboard.py tests\test_longrun4_persistence_replay_dashboard.py -q
```

结果:

```text
19 passed, 1 warning
```

编码检查:

```text
HTML/Markdown 均未发现问号串或常见中文 mojibake 乱码标记。
```

warning 来自 legacy APV2 hearing sensor 使用 Python `audioop`, 与 Public-1 无关。

## 10. 当前边界

Public-1 仍然有明确边界:

1. 它是展示入口, 不是新实验。
2. 它不证明最终开放世界通用智能。
3. 它不证明真实外部 OS 行动已经接通。
4. 它不替代论文级完整论证。
5. 它依赖 LongRun-2/3/4 当前产物, 未来产物更新后需要重新生成。

## 11. 下一步建议

下一步可以做 Public-2:

1. 把 LongRun-3 replay 窗口的可视化片段嵌入 Public 页面。
2. 增加“评论区问答版”短回答模块, 专门回答 Transformer、纯规则、泛化、算力、强化学习区别等问题。
3. 增加一张总流程图: `输入 -> 状态池 -> Bn -> Cn/C* -> 注意/感受/行动/学习 -> 持久化`。
4. 如果准备发动态或视频, 可以把 Public-1 摘要图作为封面草案。
