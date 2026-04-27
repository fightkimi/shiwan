## 回归验证：Stage B11 · assets manifest 接入代码生成

### 验证范围
- `asset_injector` 能读取 `assets/manifest.json` 并把就绪素材转成 data URI。
- `build_playable()` 能自动发现 `playable_config.json` 同目录下的 `assets/manifest.json`。
- `src.build` 生成的 `playable.html` 能真实包含内嵌素材。
- pending / missing / skipped 类素材不会阻塞构建。

### 已执行命令

```bash
./venv/bin/python -m unittest discover -s tests -p 'test_asset_injector.py'
./venv/bin/python -m unittest discover -s tests -p 'test_build_assets_integration.py'
./venv/bin/python -m unittest discover -s tests
./venv/bin/python -m tests.test_smoke
```

### 手工闭环

使用临时目录验证：

```text
playable_config.json
  -> python -m src.assets_build ...
  -> assets/generation_tasks.json
  -> python -m src.assets_generate ...
  -> assets/manifest.json 回写 generated_placeholder_2d
  -> python -m src.build ... --use-fixtures
  -> playable.html 包含 data:image/svg+xml;base64,
```

### 结果
- 新增单测通过。
- 全量单测通过：20 tests OK。
- 冒烟测试通过：66 项。
- 手工闭环通过，最终 HTML 包体约 16.76 KB，远低于 `TPL_QUIZ_HTML` 1 MB 预算。

### 剩余风险
- 真实大图以内联 data URI 进入 HTML 后可能推高包体，当前只由 `html_packer` 做最终预算拦截。
- 当前 2D 生成器仍是 SVG 占位图，不代表最终投放素材质量。
