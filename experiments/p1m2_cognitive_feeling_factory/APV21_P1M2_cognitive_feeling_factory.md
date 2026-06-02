# APV2.1 P1-M-2 认知感受通道工厂

P1-M-2 验证认知感受通道工厂: 将数量把握、证据缺口、步骤闭合、计算压力、感官清晰和自定义隐变量标准化为普通 feeling SA。

## 结论

- 总体验收: PASS
- 工厂输出普通 `feeling::*` SA, 不是答案器, 不是行动裁决器。
- 协议标签: `non_answer_judge` / `soft_state_material` / `all-SA` / `generic factory`。
- 默认覆盖 uncertainty、evidence_gap、quantity_grasp、step_closure、computation_pressure、sensory_clarity。
- 自定义领域可以通过 spec 数据加入新隐变量, 不改 controller 分支。

## 小白解释

这一步像给 AP 装了一个通用的自我状态表达接口。它不会告诉 AP 答案, 只告诉 AP 现在像是有把握、没证据、算得累、步骤好像闭合、看听是否清楚。

## 哲学护栏
- 认知感受不是答案器: quantity_grasp 不输出数字答案, step_closure 不直接提交。
- 认知感受不是能力本体: 真实能力仍来自 B/C 召回、带参行动、多 tick 展开和奖惩后果。
- 通用为主: 新领域通过 feature/spec 添加 feeling, 不改 controller 分支。
- all-SA / 全 SA 一等公民: 输出为普通 feeling::* SA, 进入状态池参与召回和行动竞争。
- 可退化可校准: 感受弱或错时, AP 仍可回看、重算、补证据, 后续由奖惩校准。

## 场景证据
### 少量物体: 一眼有数
几个以内的物体, AP 可以有较强数量把握感, 但它仍然不会直接把 feeling 当作答案。
- `computation_pressure`: 0.0
- `evidence_gap`: 0.0396
- `quantity_grasp`: 0.746
- `sensory_clarity`: 0.4768
- `step_closure`: 0.3648
- `uncertainty`: 0.0

### 数量变多: 需要数/拆分
数量变多时, 数量把握下降, 计算压力和不确定感上升; 这会推动数数/拆分/重算, 不是直接输出答案。
- `computation_pressure`: 0.6948
- `evidence_gap`: 0.1404
- `quantity_grasp`: 0.0
- `sensory_clarity`: 0.1736
- `step_closure`: 0.1044
- `uncertainty`: 0.4144

### 证据缺口: 看听不一致
视觉和听觉信息缺失或冲突时, 证据缺口和不确定感上升, 适合触发回看、重听、请求补证据等行动竞争。
- `computation_pressure`: 0.0
- `evidence_gap`: 0.9904
- `quantity_grasp`: 0.0
- `sensory_clarity`: 0.0
- `step_closure`: 0.0264
- `uncertainty`: 0.4852

### 步骤闭合: 回读后一致
行动后的预期证据命中、回读一致、反馈成功, 会产生步骤闭合感; 它只表示这一步可能完成, 后面仍可被现实反馈推翻。
- `computation_pressure`: 0.0
- `evidence_gap`: 0.0
- `quantity_grasp`: 0.108
- `sensory_clarity`: 0.3556
- `step_closure`: 0.902
- `uncertainty`: 0.0

### 感官不清晰: 需要重新采样
噪声高、视焦点不清或音频含混时, 感官清晰感下降, 证据缺口上升。
- `computation_pressure`: 0.056
- `evidence_gap`: 0.574
- `quantity_grasp`: 0.0
- `sensory_clarity`: 0.0
- `step_closure`: 0.0572
- `uncertainty`: 0.266

## 自定义扩展

`tool_safety_grasp` 通过 spec 数据添加, 用来证明新领域不需要改 controller。

## 验收条件
- [x] `design_cold_save_exists`
- [x] `self_review_cold_save_exists`
- [x] `small_quantity_has_quantity_grasp`
- [x] `large_quantity_has_computation_pressure`
- [x] `missing_evidence_has_gap_and_uncertainty`
- [x] `closed_step_has_closure`
- [x] `noisy_sensory_lowers_clarity_and_raises_gap`
- [x] `custom_spec_extends_without_controller_branch`
- [x] `channel_probe_integrates_factory_items`
- [x] `non_answer_judge_boundary_present`
- [x] `no_secret_or_bad_encoding`

## 下一步

Math-0 数字/数量/顺序积木: P1-M-2 已提供数量把握、计算压力、步骤闭合等通用隐变量底座, 可以开始做受控数学基础课程。
