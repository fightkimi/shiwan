# Stage B8 · preset 素材库接入 · 回归用例

对应方案：`docs/specs/2026-04-22-stage-b8-presets-library.md`
对应计划：`docs/plans/2026-04-22-stage-b8-presets-library-plan.md`

---

## 用例 1：preset 复制路径（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_assets_pipeline.py'
```

**预期结果**：

- `source=preset` + `asset_ref` 命中时状态为 `resolved_preset`
- 对应文件被复制进 `assets/`

---

## 用例 2：冒烟测试

**执行命令**：

```bash
python -m tests.test_smoke
```

**预期结果**：

- `src/presets_library.py`
- `presets/manifest.yaml`

被纳入骨架检查。
