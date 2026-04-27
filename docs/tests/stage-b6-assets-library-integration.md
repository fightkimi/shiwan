# Stage B6 · assets_library 最小接入 · 回归用例

对应方案：`docs/specs/2026-04-22-stage-b6-assets-library-integration.md`
对应计划：`docs/plans/2026-04-22-stage-b6-assets-library-integration-plan.md`

---

## 用例 1：`assets_library` 单测（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_assets_library.py'
```

**预期结果**：

- 相对路径能正确解析
- manifest 能被摘要为 `assets_context`
- `style_hint` / `reusable_asset_ids` 正确保留

---

## 用例 2：creative_context 带资产库摘要（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_creative_context_builder.py'
```

**预期结果**：

- `creative_context.assets_library.enabled == true`
- `creative_context.assets_library.summary.reusable_asset_ids` 非空

---

## 用例 3：spec user message 注入资产库（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_spec_agent_asset_context.py'
```

**预期结果**：

- user message 中包含 `style_hint`
- user message 中包含示例 `asset_ref`

---

## 用例 4：冒烟测试

**执行命令**：

```bash
python -m tests.test_smoke
```

**预期结果**：

- `src/assets_library.py` 被纳入骨架检查
- 示例 manifest 和示例 input 存在

---

## 用例 5：样例输入手工验证（需要真实 API）

**执行命令**：

```bash
python -m src.main inputs/example_quiz_assets.yaml --proposal P001 --no-preview
```

**检查点**：

- 输出目录存在 `assets_context.yaml`
- 其中 `enabled = true`
- `creative_context.yaml` 中也包含 `assets_library`
- 若远端 LLM 可用，可进一步检查 `playable_config.json.asset_plan.assets[*].asset_ref` 是否开始出现复用引用
