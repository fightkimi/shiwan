# Stage B9 · 生成任务清单导出 · 回归用例

对应方案：`docs/specs/2026-04-22-stage-b9-generation-task-queue.md`
对应计划：`docs/plans/2026-04-22-stage-b9-generation-task-queue-plan.md`

---

## 用例 1：生成任务单测（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_assets_generation_queue.py'
```

**预期结果**：

- `pending_generate_2d` 会进入 `generation_tasks.json`
- 任务中包含 `style_hint / brand_colors / size_tier`

---

## 用例 2：冒烟测试

**执行命令**：

```bash
python -m tests.test_smoke
```

**预期结果**：

- `tests/test_assets_generation_queue.py` 被纳入骨架检查

---

## 用例 3：素材 CLI 手工验证（不联网）

**执行命令**：

```bash
python -m src.assets_build outputs/<ts>/playable_config.json
```

**检查点**：

- 输出目录存在 `assets/generation_tasks.json`
- 若 `manifest.json` 中有 `pending_generate_2d`，则 task 数量大于 0
