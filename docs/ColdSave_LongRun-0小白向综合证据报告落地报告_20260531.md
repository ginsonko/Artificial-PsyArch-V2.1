# ColdSave: LongRun-0 小白向综合证据报告落地报告
日期: 2026-05-31
性质: 设计 -> 审查完善 -> 落地 -> 验收

## 1. 本轮完成内容

LongRun-0 已落地为一个只读的小白向综合证据报告。它读取 P1-I-3 和 P1-J-22 已通过产物, 生成 Markdown、HTML、三张 SVG 图表和一张 PNG 摘要图。

新增文件:

- `docs/ColdSave_LongRun-0小白向综合证据报告设计_20260531.md`
- `docs/ColdSave_LongRun-0小白向综合证据报告自审修正_20260531.md`
- `experiments/longrun0_public_evidence_report.py`
- `scripts/run_longrun0_public_evidence_report.py`
- `tests/test_longrun0_public_evidence_report.py`

生成产物:

- `experiments/longrun0_public_evidence_report/longrun0_public_evidence_latest.json`
- `experiments/longrun0_public_evidence_report/APV21_LongRun0_public_evidence_report.html`
- `experiments/longrun0_public_evidence_report/APV21_LongRun0_public_evidence_report.md`
- `experiments/longrun0_public_evidence_report/prediction_error_chart.svg`
- `experiments/longrun0_public_evidence_report/cstar_strength_chart.svg`
- `experiments/longrun0_public_evidence_report/attention_gradient_chart.svg`
- `experiments/longrun0_public_evidence_report/APV21_LongRun0_public_evidence_summary.png`

## 0.1 PNG 中文乱码修复

用户发现 `APV21_LongRun0_public_evidence_summary.png` 里中文显示为问号。排查后确认这是展示层生成方式问题: 之前 PNG 是通过 Windows shell 管道临时生成, 中文字面量在进入 Python/PIL 前可能已经被管道编码替换成 `?`。

修复方式:

1. 将 PNG 摘要图生成纳入 `experiments/longrun0_public_evidence_report.py` 的正式源码流程。
2. 使用 UTF-8 Python 源文件中的中文文案, 不再通过临时 shell 管道传递中文。
3. 显式优先加载 Windows 中文字体 `msyh.ttc` / `simhei.ttf` / `simsun.ttc`, 避免 PIL 默认字体无法渲染中文。
4. 将 `summary_png` 加入 `output_paths` 和专项测试。

边界: 这是报告/展示层修复, `cognition_feedback` 仍为 `none`, 不改变 AP runtime、状态池、记忆或行动流程。

## 2. 设计边界

本轮是证据表达层, 不是新的 AP 认知机制。

```text
cognition_feedback = none
```

报告只读取已有 JSON 产物, 不写回 runtime、状态池、记忆、planner 或行动器。

## 3. 证明内容

### 3.1 预测误差下降

来自 P1-I-3:

| 课程 | 初始误差 | 最终误差 | 最终 C* 正确虚能量 | 最终 top-1 Cn 正确虚能量 |
| --- | ---: | ---: | ---: | ---: |
| 文本/符号课程 | 1.0 | 0.4647 | 1.1028 | 0.2238 |
| 多模态课程 | 1.0 | 0.5443 | 4.988 | 0.709 |

解释:

- 经过混合噪声经验后, 预测误差下降。
- C* 聚合读数强于 top-1 Cn, 表示多个历史对象共同形成预测场。
- C* virtual energy 是预测强烈度/把握, 不是事件发生次数。

### 3.2 注意抢占梯度

来自 P1-J-22:

```text
total_ticks = 300
duration_seconds = 30.0
```

核心解释:

- 稳定熟悉输入不会机械抢注意。
- 异常、移动、违和更容易把视线拉过去。
- 安静窗口中可以通过短期未完成记忆恢复之前思路。

## 4. 面向小白的表达

报告中对 AP 的解释采用:

```text
AP = 白箱持续认知闭环
状态池 = 此刻认知背景
Bn = 和当前状态最像的历史记忆对象
Cn/C* = 历史对象之后发生过什么, 于是当前会预期什么
认知压 = 现实和预测不一致时的压力
```

并明确 AP 与 Transformer 的关系:

```text
AP 不是 Transformer 的同类替代品。
Transformer 更像强大的离线训练统计生成器;
AP 更像持续感受、回忆、预测、注意、行动、反馈的认知系统。
二者可以互补。
```

## 5. 当前验收

已运行:

```powershell
python -m py_compile experiments\longrun0_public_evidence_report.py scripts\run_longrun0_public_evidence_report.py
python -m pytest tests\test_longrun0_public_evidence_report.py -q
python scripts\run_longrun0_public_evidence_report.py
```

结果:

```text
LongRun-0 tests: 4 passed
LongRun-0 script: passed=true
```

后续需要补:

- 浏览器打开 HTML 的截图验收结果。

相邻回归:

```powershell
python -m pytest tests\test_longrun0_public_evidence_report.py tests\test_p1i_long_run_evidence_curriculum.py tests\test_long_horizon_prediction_error.py tests\test_continuous_multimodal_prediction_error.py tests\test_continuous_multimodal_calm_reset.py -q
```

结果:

```text
22 passed
```

P1-J 注意相邻回归:

```powershell
python -m pytest tests\test_p1j20_inattention_attention_capture.py tests\test_p1j21_attention_capture_evidence_player.py tests\test_p1j22_long_attention_gradient.py -q
```

结果:

```text
11 passed, 1 warning
```

综合轻量复验:

```powershell
python -m pytest tests\test_longrun0_public_evidence_report.py tests\test_p1i_long_run_evidence_curriculum.py tests\test_p1j22_long_attention_gradient.py -q
```

结果:

```text
12 passed, 1 warning
```

全量回归:

```powershell
python -m pytest -q tests
```

结果:

```text
279 passed, 1 skipped, 1 warning in 312.83s
```

warning 仍是 `legacy_apv2\sensors\hearing_sensor_v1.py` 的 `audioop` deprecation, 与本轮无关。

HTML/资源完整性:

```text
HTML 包含 APV2.1 LongRun-0 标题
HTML/Markdown 包含 cognition_feedback = none
HTML/Markdown 包含 C* virtual energy 与边界说明
HTML 引用了 3 张 SVG 图
3 张 SVG 均存在且包含 <svg>
PNG 摘要图已生成
```

浏览器边界:

本轮尝试使用 Codex in-app browser 打开页面时, 浏览器插件返回 `No Codex browser route is available`。因此本轮没有拿到浏览器截图, 但已完成文件级 HTML/Markdown/SVG/PNG 完整性验收。页面可直接打开:

```text
experiments\longrun0_public_evidence_report\APV21_LongRun0_public_evidence_report.html
```

## 6. 意义

LongRun-0 把“给研究者看的 JSON 指标”转换成了“给路人看的证据故事”:

```text
AP 学习后预测误差下降
AP 不是只靠一条记忆猜
AP 在连续场景里有像人的注意和不注意
展示页只读, 不污染认知流程
```

这适合作为后续对外展示、视频讲解、长跑计划说明的基础页。

## 7. 下一步建议

下一步建议做 LongRun-1:

1. 把 P1-I-3 支持更长 episode 和随机种子。
2. 在长跑中定期采样 Bn/Cn/C*、认知压、注意、行动、短期记忆。
3. 把 LongRun-0 报告页接入这些长跑曲线, 形成可持续更新的证据仪表盘。
4. 增加失败案例区, 让外界看到 AP 不是包装结果, 而是在严谨迭代。
