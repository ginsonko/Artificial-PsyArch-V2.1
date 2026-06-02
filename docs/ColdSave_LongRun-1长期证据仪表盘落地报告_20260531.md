# ColdSave: LongRun-1 长期证据仪表盘落地报告

日期: 2026-05-31

## 1. 本轮完成

LongRun-1 已落地为一个只读长期证据仪表盘。它把 LongRun-0 的单次综合报告推进为:

```text
P1-I-3 预测误差基线
+ 多个 P1-J-22 外界扰动 seed episode
+ 定期采样
+ 失败/边界区
+ 小白向 HTML/Markdown/PNG/SVG 报告
```

## 2. 设计与自审冷保存

- `docs/ColdSave_LongRun-1长期证据仪表盘设计_20260531.md`
- `docs/ColdSave_LongRun-1长期证据仪表盘自审修正_20260531.md`

关键自审修正:

1. `scenario_seed` 只改变外界场景扰动, 不是 AP 内部认知提示。
2. P1-I-3 当前作为确定性预测误差基线, 不伪装成多 seed 学习实验。
3. 报告必须保留失败/边界区。
4. 对外措辞必须写清楚: 这不是最终开放世界通用智能证明。

## 3. 代码落地

新增:

- `experiments/longrun1_evidence_dashboard.py`
- `scripts/run_longrun1_evidence_dashboard.py`
- `tests/test_longrun1_evidence_dashboard.py`

修改:

- `experiments/p1j22_long_attention_gradient.py`
  - 新增 `scenario_seed`。
  - seed 只影响外界图像的静态 episode 差异和异常阶段扰动。
  - payload 增加 `seed_semantics = external_world_disturbance_only_not_internal_cognition_hint`。
- `docs/APV2.1实验总表_20260530.md`
  - 增加 LongRun-1 仪表盘入口。

## 4. 产物

默认正式产物:

- `experiments/longrun1_evidence_dashboard/longrun1_evidence_dashboard_latest.json`
- `experiments/longrun1_evidence_dashboard/APV21_LongRun1_evidence_dashboard.html`
- `experiments/longrun1_evidence_dashboard/APV21_LongRun1_evidence_dashboard.md`
- `experiments/longrun1_evidence_dashboard/longrun1_prediction_error_by_episode.svg`
- `experiments/longrun1_evidence_dashboard/longrun1_attention_by_seed.svg`
- `experiments/longrun1_evidence_dashboard/APV21_LongRun1_summary.png`

子产物:

- `experiments/longrun1_evidence_dashboard/prediction_baseline/*`
- `experiments/longrun1_evidence_dashboard/attention_episodes/attention_seed_0/*`
- `experiments/longrun1_evidence_dashboard/attention_episodes/attention_seed_1/*`

## 5. 实际结果

正式脚本:

```text
python scripts\run_longrun1_evidence_dashboard.py
```

结果:

```json
{
  "passed": true,
  "json_path": "experiments\\longrun1_evidence_dashboard\\longrun1_evidence_dashboard_latest.json",
  "html_path": "experiments\\longrun1_evidence_dashboard\\APV21_LongRun1_evidence_dashboard.html",
  "markdown_path": "experiments\\longrun1_evidence_dashboard\\APV21_LongRun1_evidence_dashboard.md",
  "summary_png_path": "experiments\\longrun1_evidence_dashboard\\APV21_LongRun1_summary.png"
}
```

正式默认 run 摘要:

```text
conditions: 9 / 9
attention episodes: 2
total ticks: 360
humanlike time: 36.0s
seed 0: stable_side_gaze_rate=0.0, max_anomaly_side_gaze_rate=0.6667
seed 1: stable_side_gaze_rate=0.0, max_anomaly_side_gaze_rate=0.5833
```

这说明在两个不同外界扰动 seed 下, 稳定熟悉背景没有机械抢注意, 异常阶段明显更容易拉动侧向注视。

## 6. 验收

编译:

```text
python -m py_compile experiments\longrun1_evidence_dashboard.py scripts\run_longrun1_evidence_dashboard.py experiments\p1j22_long_attention_gradient.py
```

LongRun-1 专项:

```text
python -m pytest tests\test_longrun1_evidence_dashboard.py -q
```

结果:

```text
5 passed, 1 warning
```

相邻回归:

```text
python -m pytest tests\test_longrun1_evidence_dashboard.py tests\test_p1j22_long_attention_gradient.py -q
```

结果:

```text
9 passed, 1 warning
```

LongRun-0 / P1-J-22 / LongRun-1 综合相邻:

```text
python -m pytest tests\test_p1j22_long_attention_gradient.py tests\test_longrun0_public_evidence_report.py tests\test_longrun1_evidence_dashboard.py -q
```

结果:

```text
13 passed, 1 warning
```

warning 仍是 `legacy_apv2\sensors\hearing_sensor_v1.py` 的 `audioop` deprecation, 与本轮无关。

编码验收:

```text
APV21_LongRun1_evidence_dashboard.md/html:
not_final_open_world=True
not_occurrence_count=True
failure_boundary=True
question_runs=False
mojibake=False
```

PNG 验收:

```text
APV21_LongRun1_summary.png
size=(1280, 720)
mode=RGB
中文正常显示
```

## 7. 哲学意义

LongRun-1 的意义不是“更会画图”, 而是让 APV2.1 的证据开始具备长期研究形态:

1. 同一套主链证据可以反复更新。
2. 外界场景可以有 seed 扰动, 但 AP 不知道 seed, 不获得捷径。
3. 稳定熟悉环境不抢注意, 异常环境更容易抢占注意, 这个拟人图景可以跨 episode 观察。
4. P1-I-3 仍负责最小预测误差与 C* 预测场证据。
5. 报告保留失败/边界区, 不把原型包装成最终产品。

## 8. 下一步

建议下一步做 LongRun-2:

1. 增加更多 episode 和更长 tick_count, 例如 600-1800 tick。
2. 接入短期记忆/打断恢复代表项: P1-J-16、P1-J-18、P1-J-19。
3. 接入行动能动性代表项: needle_action_tendency_closure、runtime_spontaneous_commit_satisfaction。
4. 接入 P1-H 持久化 cold/warm load 审计。
5. 在仪表盘里增加失败案例回放入口。
