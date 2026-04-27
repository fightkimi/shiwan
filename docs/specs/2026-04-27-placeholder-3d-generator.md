## 技术方案：本地 3D GLB 占位生成器

### 1. 背景与目标

`TPL_3D_ISO_FARM` 已经建立了等距 3D playable 模板，但素材阶段仍会跳过 `generate_3d` 任务。这样 3D 资产无法在 manifest 中形成完整闭环，也不利于后续接真实 GLB 资产库或 AI 3D 生成 API。

本阶段目标：

- `generate_3d` 任务产出合法 `.glb` 文件，并按资产角色生成可辨识的低模占位体。
- manifest 状态从 `pending_generate_3d` 更新为 `generated_placeholder_3d`。
- generation_results 记录 3D 生成结果。
- 保持 2D SVG 占位生成不回归。

### 2. 方案设计

- 在 `src/assets_generator.py` 中新增 `_render_placeholder_glb()`。
- 输出 GLB 2.0 文件，按任务角色组合多个彩色 box primitive：
  - `animal_actor`：鸡/动物的身体、头、鸡冠、嘴、脚。
  - `machine_prop`：机器底座、机身、窗口、管道。
  - `fence_prop`：栅栏立柱和横梁。
  - `player_avatar`：头、头发、身体、四肢。
  - `environment_ground`：草地底板和道路。
- 该文件用于验证资产路径、manifest、包体和后续替换流程，也能在资产浏览里提供更接近目标品类的占位预览；但仍不代表最终商用品质美术。
- 同时为每个 GLB 产出 `previews/*_preview.svg`，让工作台“资产验收”页能直接显示缩略图，不要求策划安装 3D 查看器。
- `asset_injector` 将 `generated_placeholder_3d` 视为 ready 状态，方便后续模板或工具读取。

### 3. 风险与边界

- 当前 GLB 是程序化低模占位模型，不用于客户最终交付。
- 缩略图是基于同一套角色规则绘制的 SVG 预览，不是实时 3D 渲染截图；后续接真实资产库后可替换为正式缩略图。
- 当前 `TPL_3D_ISO_FARM` 仍未真实渲染 GLB，只完成 3D 资产文件链路。
- 下一步应接入真实低模资产库，或接 Meshy / Tripo 等 AI 3D 候选生成服务。
