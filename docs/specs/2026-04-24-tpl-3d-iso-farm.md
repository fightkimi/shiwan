## 技术方案：TPL_3D_ISO_FARM 等距 3D 试玩模板

### 1. 背景与目标

附件中的 Township 类广告不是测评页，也不是普通 2D 拖拽页，而是“等距 3D 场景 + 简单互动 + 强 CTA”的 playable。当前系统缺少 3D 模板和 3D 资产契约，导致只能生成测评或 2D mock。

本阶段先落地一个最小 3D 方向闭环：

- 新增 `TPL_3D_ISO_FARM` 模板。
- 定义农场/动物/机器/角色/围栏等 3D 场景 slots。
- 先用自包含 CSS 等距 3D 视觉实现可跑 playable，不引入外部 Three.js/PlayCanvas 运行时。
- 在 `asset_plan` 中明确 3D 资产角色，为后续 GLB 资产库和 AI 3D 候选接入留口。

### 2. 现状分析

- `templates/` 新增目录即可被 `template_picker` 自动发现。
- `build_playable()` 已支持 fixtures 构建和 assets manifest 注入。
- `slot_filler.py` 当前只支持 `TPL_QUIZ_HTML` 和 `TPL_DRAG`，新增模板需要 prompt 和校验器。
- `asset_plan_builder.py` 对 `TPL_QUIZ_HTML` 有兜底，但没有 3D 模板语义兜底。

### 3. 方案设计

本阶段采用“伪 3D 模板壳 + 3D 资产契约”的过渡方案：

- 模板视觉：固定等距镜头，CSS 3D/2.5D 场景，表现草地、机器、围栏、动物群、角色、箭头、金币和 Install CTA。
- 模板交互：点击/拖动指引按钮后收集动物，分数增长，机器启动，出现成功弹层和 CTA。
- 资产契约：`asset_plan.assets[*].asset_type` 支持 `3d_model`、`2d_image`、`ui_element`、`sfx`、`bgm`；3D 角色使用 `animal_actor`、`machine_prop`、`player_avatar`、`fence_prop` 等 role。
- 后续升级：当有真实 GLB 资产和 3D 引擎运行时时，可复用相同 slots 和 asset_plan，不推翻上游 Agent。

### 4. 风险与边界

- 本阶段不接真实 GLB 渲染，不声称达到商业 3D 资产质量。
- 本阶段不接 Meshy/Tripo API，只预留 `generate_3d` 和 `3d_model` 契约。
- 模板包体仍按单文件 HTML 控制，避免引入外部 CDN 和不可控依赖。
