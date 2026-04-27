## 技术方案：Stage B12 · 一键串联 playable 构建 CLI

### 1. 背景与目标
- B7-B11 已经分别打通：
  - `assets_build`：`asset_plan -> assets/manifest.json + generation_tasks.json`
  - `assets_generate`：`generation_tasks.json -> SVG 占位素材 + manifest 回写`
  - `build`：`playable_config.json + assets/manifest.json -> playable.html`
- 但现在需要手动跑三条命令，不适合日常 demo 和回归。
- 本阶段目标：新增一条聚合 CLI，一键完成素材准备、占位生成、HTML 构建。

验收标准：
- 支持命令：`python -m src.playable_build <playable_config.json>`
- 默认输出：
  - `<output>/assets/manifest.json`
  - `<output>/assets/generation_results.json`
  - `<output>/playable.html`
- 支持 `--use-fixtures`，便于不联网回归。
- 支持透传常用参数：`--creative`、`--output`、`--assets-context`、`--presets-manifest`、`--input-snapshot`、`--code-provider`。
- 任一步失败时清晰报错并退出，不吞异常。

不做：
- 不替代原有三个分步 CLI。
- 不接真实图片生成器。
- 不做交互式选择方案。

### 2. 现状分析
- `src/assets_pipeline.py` 已提供 `prepare_assets()`。
- `src/assets_generator.py` 已提供 `generate_placeholder_assets()`。
- `src/builders/pipeline.py` 已提供 `build_playable()`，且支持 `assets_manifest_path`。
- `src.build`、`src.assets_build`、`src.assets_generate` 是三个独立 CLI。

### 3. 方案设计
新增两层：
- `src/playable_pipeline.py`
  - 暴露 `build_full_playable()` 函数
  - 内部顺序调用 `prepare_assets()`、`generate_placeholder_assets()`、`build_playable()`
  - 输出结构化结果，方便单测和 CLI 打印
- `src/playable_build.py`
  - CLI 入口
  - 参数与现有分步 CLI 对齐
  - 打印三阶段摘要

输出目录策略：
- 不传 `--output`：沿用 config 同目录。
- 传 `--output`：`assets/` 和 `playable.html` 都写入该目录。
- `assets/manifest.json` 显式传给 `build_playable()`，避免 build 阶段误读旧 assets。

### 4. 风险与边界
- 一键 CLI 会覆盖同目录下已有 `assets/manifest.json` / `playable.html`，这与现有分步 CLI 行为一致。
- 如果不传 `--use-fixtures`，代码生成阶段仍可能调用 LLM。
- 当前占位生成器只生成 SVG 占位图，素材质量仍是后续阶段问题。
