## 技术方案：Stage B9 · 生成任务清单导出

### 1. 背景与目标

Stage B7/B8 之后，素材阶段 CLI 已能处理两类素材：

- `reuse`：查用户资产库并复制
- `preset`：查预置素材库并复制

但 `generate_2d / generate_3d` 目前还只会在 `manifest.json` 中留下 `pending_*` 状态。要让后续生成阶段真正可接，需要再补一层“任务清单导出”。

本阶段目标：

1. 素材 CLI 额外产出 `assets/generation_tasks.json`
2. 把 `pending_generate_2d` / `pending_generate_3d` 转成结构化任务
3. 自动吸收已有上下文：
   - `assets_context.style_hint`
   - `input_snapshot.yaml` 里的 `style_preference / brand_colors / size_tier`
4. 为后续真实生成器保留稳定接口

验收标准：

- `assets/generation_tasks.json` 成功生成
- 至少包含 `generate_2d` 任务的 prompt scaffold
- 无 `input_snapshot.yaml` 时也能正常产出，只是上下文较少

不做什么：

- 本阶段不真正调用 Flux / SD / 3D 生成服务
- 不做生成任务调度、重试、状态回写

### 2. 方案设计

任务清单结构：

```json
{
  "version": "1.0",
  "summary": {
    "total_tasks": 2,
    "by_kind": {
      "generate_2d": 1,
      "generate_3d": 1
    }
  },
  "tasks": [
    {
      "task_id": "GEN_001",
      "asset_id": "QUIZ_CARD",
      "kind": "generate_2d",
      "asset_type": "ui_element",
      "target_file": "images/quiz_card.webp",
      "description": "question card ui",
      "style_hint": "eastern_mystic",
      "brand_colors": ["#4A148C", "#F5F0E8"],
      "size_tier": "standard_5mb",
      "prompt_text": "Generate a ui_element asset...",
      "status": "queued"
    }
  ]
}
```

设计原则：

- 任务清单只负责“告诉后面该生成什么”
- `prompt_text` 用统一 scaffold，减少后续生成器组 prompt 的成本
- `generate_3d` 也先导出，但默认只是排队，不代表一定会自动生成

### 3. 上下文来源

- 优先 `assets_context.style_hint`
- 其次 `input_snapshot.style_preference`
- `brand_colors` / `size_tier` 取自 `input_snapshot.yaml`

自动发现规则：

- 若未显式传 `--input-snapshot`
- 则默认在 `playable_config.json` 同目录找 `input_snapshot.yaml`

### 4. 风险与边界

- 当前 `prompt_text` 只是 scaffold，不保证生成质量
- 3D 任务后续可能需要单独的人工审核和更复杂参数
