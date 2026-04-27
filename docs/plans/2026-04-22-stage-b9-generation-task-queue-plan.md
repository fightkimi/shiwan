## 执行计划：Stage B9 · 生成任务清单导出

- [ ] 1. 定义任务清单 schema
  - 做什么：明确 `generation_tasks.json` 的字段和上下文来源
  - 验收：文档清晰、字段可被后续生成器消费

- [ ] 2. 接入 `assets_pipeline.py`
  - 做什么：把 `pending_generate_2d / pending_generate_3d` 转成 tasks
  - 验收：CLI 运行后额外产出 `generation_tasks.json`

- [ ] 3. 接入 `input_snapshot.yaml`
  - 做什么：自动发现并读取 style / brand / size 信息
  - 验收：任务内可见 `style_hint / brand_colors / size_tier`

- [ ] 4. 补回归
  - 做什么：新增测试并纳入 smoke
  - 验收：单测和 smoke 通过
