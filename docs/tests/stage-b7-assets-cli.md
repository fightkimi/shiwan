# Stage B7 · 素材阶段 CLI · 回归用例

对应方案：`docs/specs/2026-04-22-stage-b7-assets-cli.md`
对应计划：`docs/plans/2026-04-22-stage-b7-assets-cli-plan.md`

---

## 用例 1：`assets_pipeline` 单测（不联网）

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_assets_pipeline.py'
```

**预期结果**：

- `reuse` 且文件存在时会复制成功
- `generate_2d` / `preset` 会产出 `pending_*` 状态
- `manifest.json` / `prepare_report.json` 都会生成

---

## 用例 2：冒烟测试

**执行命令**：

```bash
python -m tests.test_smoke
```

**预期结果**：

- `src/assets_pipeline.py`
- `src/assets_build.py`
- `tests/test_assets_pipeline.py`

都被纳入骨架检查。

---

## 用例 3：fixtures 手工验证（不联网）

**执行命令**：

```bash
python -m src.assets_build outputs/<ts>/playable_config.json --assets-context outputs/<ts>/assets_context.yaml
```

**检查点**：

- 产出 `assets/manifest.json`
- 若存在可复用真实文件，则对应文件被复制进 `assets/`
- `prepare_report.json` 中统计信息正确

---

## 用例 4：带 assets_library 样例的真实验证（需要真实 Stage A 先成功）

**执行命令**：

```bash
python -m src.main inputs/example_quiz_assets.yaml --proposal P001 --no-preview
python -m src.assets_build outputs/<ts>/playable_config.json --assets-context outputs/<ts>/assets_context.yaml
```

**检查点**：

- 若 LLM 成功产出 `asset_ref`，则 `reuse` 资产会进入校验路径
- 若样例资产文件缺失，则状态应明确标为 `missing_source_file`
