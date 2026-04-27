# Stage B10 · 最小 2D 占位生成器 · 回归用例

对应方案：`docs/specs/2026-04-22-stage-b10-placeholder-2d-generator.md`
对应计划：`docs/plans/2026-04-22-stage-b10-placeholder-2d-generator-plan.md`

---

## 用例 1：占位生成器单测（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_assets_generator.py'
```

**预期结果**：

- `generate_2d` 任务会输出 `.svg`
- manifest 对应资产状态变为 `generated_placeholder_2d`

---

## 用例 2：冒烟测试

**执行命令**：

```bash
python -m tests.test_smoke
```

**预期结果**：

- `src/assets_generator.py`
- `src/assets_generate.py`
- `tests/test_assets_generator.py`

被纳入骨架检查。

---

## 用例 3：手工闭环验证（不联网）

**执行命令**：

```bash
python -m src.assets_build outputs/<ts>/playable_config.json
python -m src.assets_generate outputs/<ts>/assets/generation_tasks.json
```

**检查点**：

- 生成 `assets/*.svg`
- `assets/generation_results.json` 存在
- `assets/manifest.json` 中相关条目状态被回写
