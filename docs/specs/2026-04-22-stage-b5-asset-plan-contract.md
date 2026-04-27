## 技术方案：Stage B5 · 素材规划契约（asset_plan）

### 1. 背景与目标

当前 Stage B 已经跑通两条链路：

- Stage A：`creative_proposals.yaml` / `playable_spec_*.md` / `playable_config.json`
- Stage B：`playable_config.json` → 模板骨架 → `playable.html`

但“素材阶段”还没有真正开始，核心原因不是缺生成模型，而是**缺一层稳定的机器可读素材契约**：

- `playable_spec_*.md` 里有人类可读的资产清单，但后续脚本不适合从 Markdown 反解析
- `playable_config.json` 目前只关心 `template_id / params / slots / size_budget`
- `slots` 里虽然已经有 `background_image / game_objects / sfx` 等字段，但它更像“模板填槽输入”，不是“素材生产计划”

本阶段目标：

1. 在 `playable_config.json` 中新增统一的 `asset_plan`
2. 由 `spec_agent` 在 Stage A 结束时同步落盘 `asset_plan.yaml`
3. 保持现有 Stage B 代码模板链路零破坏
4. 为后续“素材下载 / 复用 / 生成 / 打包”阶段提供稳定输入

验收标准：

- `playable_config.json` 新增 `asset_plan`
- `asset_plan` 即便模型没产出，也能由代码从旧 `slots` 推导出兜底版本
- `outputs/<ts>/asset_plan.yaml` 成功落盘
- 现有 `src.build`、`TPL_QUIZ_HTML`、`TPL_DRAG` 不受影响

不做什么：

- 本阶段不真正生成图片/音效/3D
- 不做联网搜素材
- 不做 `assets_library/manifest.yaml` 的完整接入与校验
- 不改模板骨架去真实加载素材文件

### 2. 现状分析

当前代码现状：

- `src/spec_agent.py`
  - 负责切分 Markdown 和 `---CONFIG-JSON---`
  - 会把 JSON 直接写成 `playable_config.json`
  - 还没有任何“素材计划归一化”逻辑
- `prompts/spec_writer.md`
  - 要求模型输出 `template_id / params / slots / size_budget`
  - 未要求输出结构化的素材来源、资产引用、生成方式
- `src/builders/pipeline.py`
  - 只消费 `template_id / params / slots`
  - 对额外字段天然兼容，不会报错

因此最佳切入点是：

- 继续让 `playable_config.json` 作为真相源
- 在其中扩充 `asset_plan`
- 把“没有 `asset_plan` 的旧输出”在 `spec_agent` 写盘前自动补齐

### 3. 方案设计

整体思路：

- Prompt 层：让 `spec_writer` 尽量直接产出 `asset_plan`
- 代码层：新增一个纯 Python 的 `asset_plan_builder`
  - 有就归一化
  - 没有就从 `slots` 推导兜底版
- 输出层：`spec_agent` 同时写 `playable_config.json` 和 `asset_plan.yaml`

### 3.1 `asset_plan` 结构

新增字段：

```json
{
  "asset_plan": {
    "version": "1.0",
    "coverage_mode": "llm_declared",
    "summary": {
      "total_assets": 6,
      "source_breakdown": {
        "generate_2d": 4,
        "preset": 2
      },
      "type_breakdown": {
        "2d_image": 4,
        "sfx": 1,
        "bgm": 1
      },
      "estimated_total_kb": 0
    },
    "assets": [
      {
        "asset_id": "BG_MAIN",
        "asset_role": "background_main",
        "asset_type": "2d_image",
        "source": "generate_2d",
        "asset_ref": null,
        "description": "mystic oriental backdrop, ink haze, moon gate",
        "dimensions": "750x1334",
        "duration_sec": null,
        "usage": ["slots.background_image"],
        "must_have": true,
        "estimated_size_kb": null,
        "notes": ""
      }
    ]
  }
}
```

字段说明：

- `version`：当前固定 `"1.0"`
- `coverage_mode`
  - `llm_declared`：模型显式给出 `asset_plan`
  - `inferred_from_slots`：代码从旧 `slots` 自动推导
- `assets[]`
  - `asset_id`：本轮素材计划内的稳定 ID
  - `asset_role`：在玩法中的职责，如 `background_main` / `draggable_item` / `ui_element`
  - `asset_type`：如 `2d_image` / `ui_element` / `sfx` / `bgm`
  - `source`：`reuse / preset / generate_2d / generate_3d`
  - `asset_ref`：当 `source = reuse / preset` 时可指向未来素材库 ID
  - `usage`：该资产被哪个 slot 或场景使用

### 3.2 兜底推导规则

当模型没有输出 `asset_plan` 时，按 `slots` 推导：

- `slots.background_image` → `background_main`
- `slots.game_objects[*]` → `game_object`
- `slots.ui_elements[*]` → `ui_element`
- `slots.draggable_items[*]` → `draggable_item`
- `slots.target_zones[*]` → `target_zone`
- `slots.sfx[*]` → `sfx_event`
- `slots.bgm` → `bgm_loop`

默认来源策略：

- 图片/UI → `generate_2d`
- 音效/BGM → `preset`

这样即便 prompt 还没完全稳定，后续素材阶段也能拿到一份最小可用素材计划。

### 3.3 落盘方式

`spec_agent` 在写 `playable_config.json` 后：

- 继续保留 `playable_config.json` 作为机器可读总配置
- 额外写一份 `asset_plan.yaml`

这样后续如果要单独调素材阶段脚本，可以直接吃 `asset_plan.yaml`，不用先读整个 config。

### 4. 实施计划

1. 修改 `prompts/spec_writer.md`
   - 在 JSON 示例和规则里增加 `asset_plan`
2. 新增 `src/asset_plan_builder.py`
   - 归一化显式 `asset_plan`
   - 从旧 `slots` 推导兜底
3. 改 `src/spec_agent.py`
   - 在 JSON 解析成功后统一补 `asset_plan`
   - 落盘 `asset_plan.yaml`
4. 改 `src/main.py`
   - 汇总输出里显示 `asset_plan.yaml`
5. 补测试和文档

### 5. 风险与边界

风险：

- prompt 短期内可能仍不稳定，`asset_plan` 字段名漂移
  - 缓解：代码层兼容 `id/type/asset_source` 等别名
- 旧模板的 `slots` 语义不完全等于“素材”
  - 缓解：先把推导版明确标记为 `coverage_mode = inferred_from_slots`
- `preset` / `reuse` 目前还没有真实素材库
  - 缓解：允许 `asset_ref = null`，先表达计划，不强制校验存在性

边界：

- 本阶段只是把“设计文档输出”变成“素材阶段输入”
- 真正的素材处理、素材查表、素材下载和打包属于后续 Stage
