# Stage B3 · TPL_DRAG 模板 + 多模板 slot_filler · 方案设计

## 1. 背景与目标

- Stage B2 已经跑通 `TPL_QUIZ_HTML`，证明了“`playable_config.json` → 模板 → playable.html”这条链路可行
- 但当前代码生成层仍是**单模板思维**：`slot_filler.py` 只认识 quiz prompt 和 quiz 校验器
- 下一步需要选一个非测评模板验证“多模板”能力，优先选择 `TPL_DRAG`

本次目标：

1. 新增 `TPL_DRAG` 的最小可运行模板
2. 把 `slot_filler.py` 从“只支持 quiz”改成“按 template_id 路由”
3. 保持单文件、可 fixtures 构建、不依赖外链

不做：

- 不接 Phaser 引擎
- 不做复杂物理系统
- 不做多模板统一 schema 抽象框架

## 2. 现状分析

- `src/builders/template_picker.py` 已支持按目录发现模板，新增模板目录即可被识别
- `src/builders/pipeline.py` 已支持 `use_fixtures=True` / `slots_override=...` 两条确定性路径
- 当前阻塞点在 `src/builders/slot_filler.py`：
  - prompt 路径写死为 `prompts/slot_filler_quiz.md`
  - 校验器写死为 quiz 的 `questions/results/tag`

## 3. 方案设计

### 3.1 模板形态

`TPL_DRAG` 采用“拖拽物体 → 目标区一一对应”的轻量 HTML 模板：

- 开场页：标题 + 副标题 + 开始按钮
- 游戏页：
  - 上方目标区
  - 下方托盘
  - 中间反馈提示
- 成功页：成功文案 + CTA

### 3.2 slots 结构

与 `TPL_QUIZ_HTML` 明显不同，最小字段如下：

```json
{
  "title": "...",
  "subtitle": "...",
  "instruction_text": "...",
  "draggable_items": [
    {"id": "item_01", "label": "...", "sublabel": "...", "match_key": "..."}
  ],
  "target_zones": [
    {"id": "zone_01", "label": "...", "hint": "...", "match_key": "..."}
  ],
  "success_state": {"title": "...", "subtitle": "..."},
  "cta": {"text": "...", "url": "..."}
}
```

校验重点：

- item / zone 数量一致
- `match_key` 集合完全相同
- 每个元素都带最小必需字段

### 3.3 slot_filler 改造

不做大一统框架，先做最小路由：

- `TPL_QUIZ_HTML` → `prompts/slot_filler_quiz.md` + `_validate_quiz_slots`
- `TPL_DRAG` → `prompts/slot_filler_drag.md` + `_validate_drag_slots`

这样可以先把多模板形态打通，后续 `TPL_TAP/SWIPE/DRAW/CHOICE` 沿同样结构补齐。

## 4. 风险与边界

- HTML 拖拽在移动端不能依赖原生 `dragstart/drop`，需用 pointer 事件手写
- 当前模板只覆盖“一一拖拽匹配”，不覆盖“连续拖拽合成”“多步拖拽链式反应”
- 真正的 LLM 填槽因为 provider 可用性可能受外部 API 波动影响，本次优先保证 fixtures / 确定性构建闭环
