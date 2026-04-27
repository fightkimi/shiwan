# Stage B5 · 素材规划契约（asset_plan）· 回归用例

对应方案：`docs/specs/2026-04-22-stage-b5-asset-plan-contract.md`
对应计划：`docs/plans/2026-04-22-stage-b5-asset-plan-contract-plan.md`

---

## 用例 1：`asset_plan_builder` 单测（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_asset_plan_builder.py'
```

**预期结果**：

- 显式 `asset_plan` 会被归一化
- 老的 `slots` 输入能自动推导出 `asset_plan`
- `coverage_mode` 正确区分 `llm_declared` / `inferred_from_slots`

---

## 用例 2：冒烟测试

**执行命令**：

```bash
python -m tests.test_smoke
```

**预期结果**：

- `src/asset_plan_builder.py` 被纳入骨架检查
- `playable_config.json` 深度校验包含 `asset_plan`

---

## 用例 3：真实 Stage A 手工验证（需要真实 API）

**执行命令**：

```bash
python -m src.main inputs/example_quiz.yaml --proposal P001 --no-preview
```

**检查点**：

- `outputs/<ts>/playable_config.json` 存在
- 其中包含 `asset_plan`
- `outputs/<ts>/asset_plan.yaml` 存在
- `asset_plan.coverage_mode` 为：
  - `llm_declared`：说明 prompt 已直接产出
  - 或 `inferred_from_slots`：说明兜底推导生效

**说明**：

- 两种结果都算通过，只要结构完整、字段可读、能给后续素材阶段使用即可
