# APV2.1 P1-L-20 不确定性克制与补证据 replay 小白展示落地报告

日期: 2026-06-01

## 本轮目标

把 P1-L-19 的开放多模态不确定性与克制提交实验, 做成更适合小白观看的 replay 展示页, 尤其强化情绪/认知感受面板。

本轮没有修改 AP 认知主链, 没有新增 teacher 行为, 没有改 planner/core。P1-L-20 是只读展示层。

## 落地文件

新增设计与自审:

- `docs/ColdSave_P1-L-20不确定性克制补证据replay小白展示设计_20260601.md`
- `docs/ColdSave_P1-L-20不确定性克制补证据replay小白展示自审_20260601.md`

新增实现:

- `experiments/p1l20_uncertainty_restraint_replay_showcase.py`
- `scripts/run_p1l20_uncertainty_restraint_replay_showcase.py`
- `tests/test_p1l20_uncertainty_restraint_replay_showcase.py`

新增输出:

- `experiments/p1l20_uncertainty_restraint_replay_showcase/APV21_P1L20_uncertainty_restraint_replay_showcase.html`
- `experiments/p1l20_uncertainty_restraint_replay_showcase/APV21_P1L20_uncertainty_restraint_replay_showcase.md`
- `experiments/p1l20_uncertainty_restraint_replay_showcase/P1L20_FINAL_REPORT.md`
- `experiments/p1l20_uncertainty_restraint_replay_showcase/APV21_P1L20_summary.png`
- `experiments/p1l20_uncertainty_restraint_replay_showcase/p1l20_uncertainty_restraint_replay_showcase_latest.json`

## 设计落实

P1-L-20 读取 P1-L-19 的 78 个 frame, 重新组织为:

- 结论卡: P1-L-19 passed、teacher-off 三项为 0、清楚例提交、模糊例未提交、缺音频未提交、补证据后提交。
- 四段故事时间轴: 清楚证据、视觉/听觉冲突、缺关键音频、先冲突后解决。
- 连续 tick replay: 当前草稿、selected actions、状态场能量、行动驱动力。
- 情绪/认知感受面板: uncertainty、grasp、dissonance、pressure、surprise、evidence_gap。
- 展示派生标签: hesitation、evidence_seeking、restraint、closure。

所有展示派生标签都标明 `展示派生, 不回写 AP`。它们只帮助小白读懂 trace, 不参与 AP 下一 tick 的行动竞争。

## 核心结果

脚本输出 summary:

- `passed=True`
- `source_passed=True`
- `teacher_off_counts={'action_bias': 0, 'state_items': 0, 'feedback': 0}`
- `frame_count=78`
- `keyframe_count=9`
- 清楚例提交: `黄色苹果在左边`
- 模糊冲突例: 未提交
- 缺音频例: 未提交
- 冲突解决后提交: `绿色苹果在右边`

关键帧覆盖:

- clear_commit
- ambiguous_restraint
- missing_evidence_restraint
- evidence_request_or_resample
- resolved_after_restraint
- final_commit

## 验收命令与结果

已运行:

```powershell
python scripts\run_p1l20_uncertainty_restraint_replay_showcase.py
python -m py_compile experiments\p1l20_uncertainty_restraint_replay_showcase.py scripts\run_p1l20_uncertainty_restraint_replay_showcase.py tests\test_p1l20_uncertainty_restraint_replay_showcase.py
python -m pytest -q tests\test_p1l20_uncertainty_restraint_replay_showcase.py
python -m pytest -q tests\test_p1l19_open_uncertainty_multimodal_restraint.py
python -m pytest -q tests\test_p1l18_long_evidence_replay_showcase.py
python -m pytest -q tests\test_p1l16_multimodal_openworld_generalization.py
python -m pytest -q tests\test_p1l17_multimodal_multitask_teacher_off.py
python -m pytest -q tests\test_p1l20_uncertainty_restraint_replay_showcase.py tests\test_p1l19_open_uncertainty_multimodal_restraint.py
```

结果:

- P1-L-20: `5 passed`
- P1-L-19: `4 passed`
- P1-L-18: `4 passed`
- P1-L-16: `4 passed`
- P1-L-17: `4 passed`
- P1-L-20 + P1-L-19 合并重跑: `9 passed`

仅有 warning:

- `legacy_apv2\sensors\hearing_sensor_v1.py` 的 `audioop` Python 3.13 弃用 warning, 与本轮无关。

## 产物清洁检查

已扫描 HTML/Markdown/FINAL_REPORT/JSON:

- 无 `sk-`
- 无 `???`
- 无 Unicode replacement char
- PNG 生成成功, 文件大小 72321 bytes

## 浏览器检查说明

尝试用 Codex 内置浏览器打开本地 file URL 时, 浏览器安全策略阻止了该 file URL。没有绕过安全策略。

因此本轮浏览器检查以本地文件生成、HTML/JSON 文本扫描、PNG 生成和 pytest 验收为准。用户可以直接打开:

`experiments/p1l20_uncertainty_restraint_replay_showcase/APV21_P1L20_uncertainty_restraint_replay_showcase.html`

## 哲学一致性结论

P1-L-20 符合当前 AP 图景:

- 它没有把 "不确定就必须等待" 写成硬规则。
- 它没有通过教师系统给最终变体注入 action_bias/state_items/feedback。
- 它没有把情绪面板变成新的认知模块。
- 它保持 all-SA 一等公民展示: 视觉、听觉、文本、行动、认知感受、证据缺口都保留在证据链中。
- 它强调开放世界价值: 不确定时能回看、等待、补证据, 比强行提交更重要。

## 下一步建议

P1-L-20 已经把 P1-L-19 的 "克制/补证据" 讲清楚了。下一步更自然的是 P1-L-21:

更长开放多模态不确定性 episode, 包含多次证据冲突、证据恢复、错误补证据、误判后修订、多个任务之间的不确定性迁移, 并继续保持 teacher-off 和 display-only 报告边界。

它可以进一步证明: AP 不只是一次性会克制, 而是在几十秒甚至更长的开放式受控场景里, 能持续地在 "写作/回读/补证据/等待/提交" 之间动态切换。
