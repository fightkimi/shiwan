# Stage B3 · TPL_DRAG · 执行计划

- 方案：`docs/specs/2026-04-22-stage-b3-tpl-drag.md`
- 目标：新增一个非 quiz 模板，并把 `slot_filler` 抬成最小多模板路由

## 步骤

- [x] 1. 新建模板目录 `templates/TPL_DRAG/`
  - 内容：`manifest.yaml` / `skeleton/index.html.j2` / `fixtures/sample_slots.json` / `README.md`
  - 验收：`template_picker.list_available_templates()` 可看到 `TPL_DRAG`

- [x] 2. 改造 `src/builders/slot_filler.py`
  - 内容：按 `template_id` 选择 prompt 和校验器
  - 验收：`TPL_QUIZ_HTML` 不回归，`TPL_DRAG` 可通过 fixtures/override 路径构建

- [x] 3. 新增 drag 专用 prompt
  - 内容：`prompts/slot_filler_drag.md`
  - 验收：结构字段与 `manifest.yaml` 对齐

- [x] 4. 补测试与 smoke
  - 内容：`tests/test_drag_template_pipeline.py`、`tests/test_smoke.py`
  - 验收：fixtures 路径能生成 `playable.html`，smoke 全绿

- [x] 5. 补文档
  - 内容：本计划、方案、测试说明、项目进度
  - 验收：后续接手人可从 docs 中读懂设计意图
