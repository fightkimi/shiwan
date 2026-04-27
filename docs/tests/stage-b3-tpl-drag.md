# Stage B3 · TPL_DRAG 回归用例

对应方案：`docs/specs/2026-04-22-stage-b3-tpl-drag.md`
对应计划：`docs/plans/2026-04-22-stage-b3-tpl-drag-plan.md`

> 所有命令在项目根目录执行，假设已 `source venv/bin/activate`。

---

## 用例 1：fixtures 路径独立构建

**场景**：验证 `TPL_DRAG` 在不联网情况下可直接渲染 `playable.html`。

**执行命令**：

```bash
python -m src.build /tmp/tpl_drag/playable_config.json --use-fixtures --output /tmp/tpl_drag
```

如果 `/tmp/tpl_drag/playable_config.json` 不存在，先写：

```json
{"template_id":"TPL_DRAG","params":{}}
```

**预期结果**：

- 终端打印 `模板：TPL_DRAG`
- `slots 来源：fixtures`
- 产物 `/tmp/tpl_drag/playable.html` 存在
- 浏览器打开后可完成：
  - 开场
  - 把 3 个物体拖到对应目标区
  - 进入成功页

---

## 用例 2：单测回归

**执行命令**：

```bash
python -m unittest discover -s tests -p 'test_drag_template_pipeline.py'
```

**预期结果**：测试通过，且 HTML 内含 `把灵符拖回神龛` 等 fixtures 文案。

---

## 用例 3：多模板 smoke

**执行命令**：

```bash
python -m tests.test_smoke
```

**预期结果**：

- `templates/TPL_DRAG/` 三文件被纳入骨架检查
- `prompts/slot_filler_drag.md` 被纳入骨架检查
- 整体 smoke 全绿
