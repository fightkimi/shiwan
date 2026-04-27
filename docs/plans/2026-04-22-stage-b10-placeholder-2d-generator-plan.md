## 执行计划：Stage B10 · 最小 2D 占位生成器

- [ ] 1. 新增内部生成模块
  - 做什么：读取 `generation_tasks.json`，生成 SVG 占位图
  - 涉及：`src/assets_generator.py`
  - 验收：至少 1 条 `generate_2d` 任务能产出 SVG

- [ ] 2. 新增 CLI
  - 做什么：实现 `python -m src.assets_generate <generation_tasks.json>`
  - 涉及：`src/assets_generate.py`
  - 验收：自动发现同目录 manifest 并回写

- [ ] 3. 回写 manifest
  - 做什么：把对应资产状态改为 `generated_placeholder_2d`
  - 验收：manifest 中 `output_file` 改成 `.svg`

- [ ] 4. 测试与文档
  - 做什么：补测试与 smoke
  - 验收：不联网验证通过
