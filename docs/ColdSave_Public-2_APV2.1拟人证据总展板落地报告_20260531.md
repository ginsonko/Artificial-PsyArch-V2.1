# ColdSave: Public-2 APV2.1 拟人证据总展板落地报告

日期: 2026-05-31

## 1. 本轮完成

Public-2 已落地为 APV2.1 的拟人证据总展板。它读取 LongRun-2/3/4/5 已通过的证据, 生成一份更适合路人、朋友、评论区读者和初次评审观看的公开展示入口。

本轮没有新增 AP 认知规则, 没有修改 runtime, 没有把展示结论写回 AP。展示层固定:

```text
cognition_feedback = none
```

## 2. 设计与自审冷保存

- `docs/ColdSave_Public-2_APV2.1拟人证据总展板设计_20260531.md`
- `docs/ColdSave_Public-2_APV2.1拟人证据总展板自审修正_20260531.md`

关键设计结论:

1. Public-2 是只读证据表达层, 不是认知干预层。
2. 只读取 LongRun-2/3/4/5 的结构化指标、passed 状态和边界字段。
3. 面向路人的中文解释由 Public-2 重新生成, 避免上游旧文案编码噪声污染公开展板。
4. LongRun-5 的时间适用性证据必须写成“旧记忆影响力变淡”, 不能写成“旧记忆被删除”。
5. 必须保留 AP 哲学基线: `C* virtual energy = 预测强烈度/把握, 不是发生次数`; `所有 SA 都是一等公民`。

## 3. 代码落地

新增:

- `experiments/public2_apv21_humanlike_evidence_showcase.py`
- `scripts/run_public2_apv21_humanlike_evidence_showcase.py`
- `tests/test_public2_apv21_humanlike_evidence_showcase.py`

修改:

- `docs/APV2.1实验总表_20260530.md`
  - 增加 Public-2 APV2.1 拟人证据总展板入口。

## 4. 正式产物

默认正式产物:

- `experiments/public2_apv21_humanlike_evidence_showcase/public2_apv21_humanlike_evidence_latest.json`
- `experiments/public2_apv21_humanlike_evidence_showcase/APV21_Public2_humanlike_evidence_showcase.html`
- `experiments/public2_apv21_humanlike_evidence_showcase/APV21_Public2_humanlike_evidence_showcase.md`
- `experiments/public2_apv21_humanlike_evidence_showcase/public2_evidence_map.svg`
- `experiments/public2_apv21_humanlike_evidence_showcase/APV21_Public2_summary.png`

正式脚本:

```text
python scripts\run_public2_apv21_humanlike_evidence_showcase.py
```

实际输出:

```json
{
  "passed": true,
  "json_path": "experiments\\public2_apv21_humanlike_evidence_showcase\\public2_apv21_humanlike_evidence_latest.json",
  "html_path": "experiments\\public2_apv21_humanlike_evidence_showcase\\APV21_Public2_humanlike_evidence_showcase.html",
  "markdown_path": "experiments\\public2_apv21_humanlike_evidence_showcase\\APV21_Public2_humanlike_evidence_showcase.md",
  "evidence_map_path": "experiments\\public2_apv21_humanlike_evidence_showcase\\public2_evidence_map.svg",
  "summary_png_path": "experiments\\public2_apv21_humanlike_evidence_showcase\\APV21_Public2_summary.png"
}
```

产物大小:

```text
APV21_Public2_humanlike_evidence_showcase.html  26365 bytes
APV21_Public2_humanlike_evidence_showcase.md     6288 bytes
APV21_Public2_summary.png                      105211 bytes
public2_apv21_humanlike_evidence_latest.json    13213 bytes
public2_evidence_map.svg                         6328 bytes
```

## 5. Public-2 关键指标

Public-2 汇总:

```text
LongRun-2 综合能力代表项: 5 / 5
LongRun-3 连续拟人时间: 1200 tick / 120.0s
LongRun-3 平均异常抢占增益: 0.6
LongRun-4 持久化一致性: 12 / 12
LongRun-5 旧创伤适用性下降: 0.6876
LongRun-5 新回忆权重增长: 0.8012
LongRun-5 旧惩罚压制下降: 0.0887
```

source 状态:

```text
longrun2=True
longrun3=True
longrun4=True
longrun5=True
```

source cognition feedback:

```text
longrun2=none
longrun3=none
longrun4=none
longrun5=none
```

## 6. 展板内容

Public-2 页面包含:

- AP 是什么。
- 小白解释。
- 哲学解释。
- 四类拟人证据:
  1. 预测、注意、短期记忆和行动倾向开始闭环。
  2. 熟悉环境不抢注意, 异常会把视线拉过去。
  3. 经验保存后, 新 runtime 还能 warm-load 想起来。
  4. 时间抚平创伤, 新回忆覆盖, 复健找回手感。
- LongRun-2 能力地图。
- 常见问题:
  - AP 是什么?
  - AP 是不是 Transformer?
  - AP 是不是纯规则系统?
  - AP 有没有泛化能力?
  - 低算力为什么可能成立?
  - Public-2 会不会反过来影响 AP?
- 证明了什么。
- 没证明什么。
- 公开展示边界。

## 7. AP 哲学解释

Public-2 没有损伤 AP 主链。

它保持了以下哲学:

- 统一状态场: 外界输入、行动、感受、情绪、反馈和控制节点都是 SA, 都是一等公民。
- 预测能量语义: C* virtual energy 是预测强烈度/把握, 不是发生次数。
- 时间不是删除器: 时间适用性只调制旧经验的当前影响力, 不删除旧记忆。
- 展示不是认知: Public-2 只读证据, `cognition_feedback = none`。
- 行动 drive 边界: 内部行动节点 drive 不等同于真实 OS/鼠标键盘外部执行。

对小白可以这样解释:

```text
AP 不是一次性生成答案的模型, 更像一个可以持续看、想、预测、回忆、行动倾向和学习的白箱心智核心。
这次 Public-2 不是让它变聪明, 而是把它已经通过的证据放到一张更容易看懂的总展板上。
```

## 8. 严谨验收

语法检查:

```text
python -m py_compile experiments\public2_apv21_humanlike_evidence_showcase.py scripts\run_public2_apv21_humanlike_evidence_showcase.py
```

结果: 通过。

Public-2 专项:

```text
python -m pytest -q tests\test_public2_apv21_humanlike_evidence_showcase.py
```

结果:

```text
6 passed
```

相邻回归:

```text
python -m pytest -q tests\test_public1_evidence_showcase.py tests\test_longrun5_temporal_applicability_dashboard.py tests\test_public2_apv21_humanlike_evidence_showcase.py
```

结果:

```text
16 passed, 1 warning
```

warning 来自 legacy APV2 hearing sensor 使用 Python `audioop`, 与 Public-2 无关。

编码检查:

```text
Select-String -Path experiments\public2_apv21_humanlike_evidence_showcase\APV21_Public2_humanlike_evidence_showcase.html,experiments\public2_apv21_humanlike_evidence_showcase\APV21_Public2_humanlike_evidence_showcase.md -Pattern "\?\?\?|涓|锟"
```

结果: 无匹配。

浏览器验收:

使用本地静态服务打开:

```text
http://127.0.0.1:8772/experiments/public2_apv21_humanlike_evidence_showcase/APV21_Public2_humanlike_evidence_showcase.html
```

浏览器读取结果:

```json
{
  "title": "APV2.1 拟人认知证据总展板",
  "h1": "APV2.1 拟人认知证据总展板",
  "hasBad": false,
  "hasFeedback": true,
  "hasLongRun5": true,
  "hasBoundary": true,
  "imageCount": 1,
  "noHorizontalOverflow": true,
  "metricCount": 5,
  "storyCount": 4,
  "capCount": 5
}
```

说明:

- 当前浏览器插件策略阻止直接打开原先的 `file://` LongRun-5 标签。
- 已用本地 HTTP 静态服务完成 Public-2 页面验收。
- 页面无空白, 无编码坏味道, 证据图显示, 窄宽度下无横向溢出。

## 9. 当前边界

Public-2 仍然有明确边界:

- 不是最终开放世界通用智能证明。
- 不是小时级/天级真实连续生命体长跑。
- LongRun-5 是真实 tick 尺度的天/月稀疏采样, 不是实际连续运行 120 天。
- 内部行动节点 drive, 不是真实 OS/鼠标键盘外部执行。
- 真实 PostgreSQL 未配置时是环境边界。
- 当前原型仍有先天规则和工程脚手架。

## 10. 下一步建议

下一步更适合做 LongRun-6 / Public-3 的前置准备:

1. 把 Public-2 的证据总展板作为“路人入口”保留。
2. 继续做更长 episode、多 seed、真实多模态输入和真实持久化环境的长期验证。
3. 后续如果要公开发布, 可以用 Public-2 HTML 作为正文入口, 用 `APV21_Public2_summary.png` 作为封面草案。
4. 真正要继续增强硬证据时, 优先补真实 PostgreSQL roundtrip、更多随机种子和更长时间窗口, 而不是只继续堆文案。
