## 回归验证：Stage B12 · 一键串联 playable 构建 CLI

### 验证范围
- `build_full_playable()` 能串联：
  - `prepare_assets()`
  - `generate_placeholder_assets()`
  - `build_playable()`
- `python -m src.playable_build <playable_config.json>` 能从命令行一键输出素材和 HTML。
- `--use-fixtures` 下不依赖 LLM，适合稳定回归。
- CLI 展示的是生成后的最终素材状态，而不是生成前的 pending 状态。

### 已执行命令

```bash
./venv/bin/python -m unittest discover -s tests -p 'test_playable_pipeline.py'
./venv/bin/python -m unittest discover -s tests
./venv/bin/python -m tests.test_smoke
```

### 手工 CLI 验证

使用临时目录构造 `playable_config.json` 和 `input_snapshot.yaml` 后执行：

```bash
./venv/bin/python -m src.playable_build "$tmpdir/playable_config.json" \
  --use-fixtures \
  --output "$tmpdir/dist" \
  --input-snapshot "$tmpdir/input_snapshot.yaml"
```

确认输出：
- `dist/assets/manifest.json`
- `dist/assets/generation_results.json`
- `dist/playable.html`
- `playable.html` 包含 `data:image/svg+xml;base64,`
- CLI 状态显示 `generated_placeholder_2d`

### 剩余风险
- 非 fixtures 模式仍会调用 LLM，可能受 provider 超时影响。
- 一键 CLI 会覆盖输出目录下的 `assets/` 和 `playable.html`，与现有分步 CLI 行为一致。
