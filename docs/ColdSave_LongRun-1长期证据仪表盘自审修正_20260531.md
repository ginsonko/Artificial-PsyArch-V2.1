# ColdSave: LongRun-1 长期证据仪表盘自审修正

日期: 2026-05-31

## 1. 设计自审结论

LongRun-1 方案可以通过, 但必须做三处修正, 避免展示层过度声称或损伤 AP 哲学。

## 2. 修正一: seed 不能伪装成 AP 内部自由意志

风险:

如果报告写成“AP 在不同 seed 下自己随机思考”, 会误导读者。当前 LongRun-1 的 seed 只应该是外界场景扰动 seed。

修正:

所有字段统一写为:

```text
scenario_seed
external_world_seed
```

报告解释为:

```text
seed 只改变外界输入的细节, AP 不知道 seed, 仍按状态池和行动闭环运行。
```

## 3. 修正二: LongRun-1 不应把 P1-I-3 每个 seed 都重跑成“随机学习”

风险:

P1-I-3 当前是确定性综合课程。如果每个 episode 都重复跑一遍但没有实际扰动, 会造成“多 seed 学习稳定性”的假象。

修正:

第一版 LongRun-1:

- P1-I-3 作为全局学习/预测误差基线证据运行一次。
- P1-J-22 作为多 seed 外界连续场景证据运行多次。
- 仪表盘明确区分:
  - prediction baseline: deterministic curriculum evidence
  - attention episodes: seeded external-world disturbance evidence

后续如果 P1-I 课程本身加入外界噪声 seed, 再升级为多 seed 学习曲线。

## 4. 修正三: 失败区必须存在

风险:

如果仪表盘只展示通过项, 对外像包装结果, 不像研究报告。

修正:

JSON/HTML/Markdown 都必须包含 `failure_notes` / `boundary_notes`。

本轮如果没有失败, 也写:

```text
本轮没有观察到验收失败; 这只代表当前配置下通过, 不代表开放世界最终证明。
```

## 5. 修正四: 小白向措辞不能夸大

允许说:

```text
当前展示了更长窗口、多外界扰动下的原型稳定证据。
```

不允许说:

```text
AP 已经证明人类级通用智能。
```

## 6. 修正后验收

最终报告中必须能看到:

- `cognition_feedback = none`
- `scenario_seed`
- `C* virtual energy = 预测强烈度/把握, 不是发生次数`
- `不是最终开放世界通用智能证明`
- 失败/边界区
