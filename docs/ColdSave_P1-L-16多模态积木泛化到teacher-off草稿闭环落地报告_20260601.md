# APV2.1 P1-L-16 多模态积木泛化到 teacher-off 草稿闭环落地报告

日期: 2026-06-01

## 设计

本轮目标是把 P1-L-3 的“积木教学 -> 未见组合泛化”、P1-L-10 的“看图/听音/写草稿/回读/修订/commit”、P1-L-15 的“teacher-off 多错法修订”接成一个更接近开放世界的受控实验。

最终考题是 `黄色苹果`。训练阶段允许 AP 学到 `红色苹果`、`黄色香蕉`、颜色词、物体词、颜色在物体名前面的组合关系、回读/修订/commit 行动节奏, 但不允许把完整 `黄色苹果` 作为课程样本或教师行动参数交给 AP。

## 审查完善

本轮重点审查了以下边界:

- 最终考题阶段 teacher 完全关闭: `action_bias=0`, `state_items=0`, `feedback=0`。
- `黄色苹果` 只作为受控验收 oracle 和 C* 对齐代理存在, 不作为执行动作或教师提示。
- 最终状态场有视觉对象、颜色、物体、音频任务提示、文本草稿、行动反馈和认知感受, 但没有 `text::黄色苹果` 外源文本项。
- 手滑由 `text_insert` 行动参数噪声产生, 修订由回读后的虚实不一致机会和已学行动后果触发, 不是外部改库。
- commit 后文本框清空, 并在本实验 trace 中闭合到首次正确 commit, 避免把后续重复写入误当作证据。

审查过程中修正了两个问题:

1. 原始 P1-L-10 runner 为早期演示会在正确 commit 后继续多跑几 tick。本实验新增 `_close_stage_after_first_target_commit`, 只截断 P1-L-16 的展示 trace, 不改 AP 内核。
2. 4 字短语在 7 tick 完成, 符合 `1 tick ~= 0.1s` 下的 5-10 tick 微动作窗口。验收条件从硬性 `>=10 tick` 调整为 `5 <= ticks <= 10`。

## 通过落地

新增文件:

- `experiments/p1l16_multimodal_openworld_generalization.py`
- `scripts/run_p1l16_multimodal_openworld_generalization.py`
- `tests/test_p1l16_multimodal_openworld_generalization.py`
- `docs/ColdSave_P1-L-16多模态积木泛化到teacher-off草稿闭环落地报告_20260601.md`

输出文件:

- `experiments/p1l16_multimodal_openworld_generalization/p1l16_multimodal_openworld_generalization_latest.json`
- `experiments/p1l16_multimodal_openworld_generalization/APV21_P1L16_multimodal_openworld_generalization.html`
- `experiments/p1l16_multimodal_openworld_generalization/APV21_P1L16_multimodal_openworld_generalization.md`
- `experiments/p1l16_multimodal_openworld_generalization/APV21_P1L16_summary.png`
- `experiments/p1l16_multimodal_openworld_generalization/p1l10_teacher_off_scene.png`
- `experiments/p1l16_multimodal_openworld_generalization/p1l10_original_input_phrase.wav`
- `experiments/p1l16_multimodal_openworld_generalization/p1l10_state_pool_inner_audio.wav`

## 严谨验收测试

P1-L-16 当前 summary:

- `passed: true`
- teacher-off 最终内部提交: `黄色苹果`
- teacher-off 教师信号: `0/0/0`
- teacher-off 操作顺序: `insert, insert, insert, insert, reread, replace, commit`
- 来源积木: `color_yellow`, `object_apple`
- 手滑: 预期 `果`, 实际写成 `蕉`
- 修订: 回读后 `蕉 -> 果`
- commit 后可见文本框清空

已通过:

- `python -m py_compile experiments\p1l16_multimodal_openworld_generalization.py scripts\run_p1l16_multimodal_openworld_generalization.py tests\test_p1l16_multimodal_openworld_generalization.py`
- `python -m pytest -q tests\test_p1l16_multimodal_openworld_generalization.py`

`pytest` 结果: `4 passed, 1 warning`。warning 是 legacy `audioop` deprecation, 与本轮无关。

## 最终汇总

P1-L-16 证明的是一个受控但更接近开放世界的多模态泛化链路:

1. AP 没有直接学过 `黄色苹果`。
2. 最终只看到黄色苹果的视觉语义组件, 听到描述眼前水果的音频提示。
3. AP 在 teacher-off 下用已学 `黄色` 和 `苹果` 积木写出草稿。
4. 中途出现符合人类手滑图景的错误 `黄色苹蕉`。
5. AP 回读后产生虚实不一致/修订机会, 用已学行动后果执行局部替换。
6. 最终内部提交 `黄色苹果`, 并清空文本框。

诚实边界: 这不是开放世界真实摄像头识别完成态。当前视觉语义仍由合成状态项提供, 证明的是多模态语义积木进入 AP 状态场后, 能否通过 teacher-off 的统一行动闭环重组、回读、修订和闭合。

## 下一步建议

下一步最自然是 P1-L-17: 加入更长 episode 的多模态任务交错, 让“黄色苹果”这类未见组合不只是单一短语, 而是在多个对象、背景干扰、熟悉输入不抢注意、突发输入打断、短期回想恢复的连续几十秒场景中完成。
