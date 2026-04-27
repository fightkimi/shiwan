# Stage B4 · 创意输入层升级（三源融合）· 回归用例

对应方案：`docs/specs/2026-04-22-stage-b4-creative-context-fusion.md`
对应计划：`docs/plans/2026-04-22-stage-b4-creative-context-fusion-plan.md`

> Phase 1 只覆盖“人工方向 + creative_context”，不覆盖联网搜索实现。

---

## 用例 1：creative_context_builder 单测（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_creative_context_builder.py'
```

**预期结果**：

- `human_direction.bullets` 被正确解析
- `web_findings.enabled == false`
- `local_cases.selected_case_ids` 非空

---

## 用例 2：creative_agent 新输入消息组装（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_creative_agent_context_message.py'
```

**预期结果**：

- user message 中包含：
  - `human_direction > web_findings > local_cases`
  - 人工方向 bullet
  - 本地案例 `case_id`

---

## 用例 3：老的 creative 校验不回归（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_creative_agent_validation.py'
```

**预期结果**：

- 测评类输出后校验仍通过
- 题材分布校验仍生效

---

## 用例 4：冒烟测试

**执行命令**：

```bash
python -m tests.test_smoke
```

**预期结果**：

- `src/creative_context_builder.py` 被纳入骨架检查
- 整体 smoke 全绿

---

## 用例 5：CLI 人工方向手工验证（需要真实 API）

**执行命令**：

```bash
python -m src.main inputs/example_quiz.yaml \
  --creative-direction "不要做传统算命擦边，至少 1 套方案要有截图分享冲动" \
  --proposal P001 \
  --no-preview
```

**检查点**：

- `outputs/<ts>/creative_context.yaml` 存在
- 其中 `human_direction.enabled = true`
- `human_direction.bullets` 含传入文案
- 日志中打印“已注入人工创意方向”

**说明**：

- 本用例会真实调用 LLM，若外部 provider 超时，先确认 provider 可用性，再看 Phase 1 逻辑
