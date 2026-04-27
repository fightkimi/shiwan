## 技术方案：Stage B6 · assets_library 最小接入

### 1. 背景与目标

Stage B5 已经把 `asset_plan` 接到了 `playable_config.json`，解决了“素材阶段输入契约”的问题。但当前 `asset_plan` 仍然是抽象计划：

- 还不知道项目里有没有现成资产可复用
- `asset_ref` 还没有真实上下文可引用
- 创意和 spec 阶段都还没真正“看见”用户已有资产库

PRD v1.1 已明确要求：

- `product_brief.assets_library` 可指向 `assets_library/manifest.yaml`
- 创意阶段优先考虑“复用现有资产”
- 设计文档阶段若存在可复用资产，应优先输出 `asset_ref`

本阶段目标：

1. 让命令行入口能读取 `product_brief.assets_library`
2. 把 `assets_library/manifest.yaml` 解析成统一摘要 `assets_context`
3. 把 `assets_context` 注入 creative / spec 两条 LLM 输入链路
4. 在输出目录落盘 `assets_context.yaml`

验收标准：

- 当 brief 含 `assets_library` 路径时，程序能正确解析 manifest
- `creative_context.yaml` 里能看到资产库摘要
- `spec_agent` 的 user message 能拿到资产库摘要
- 现有无资产库输入的老路径完全不受影响

不做什么：

- 本阶段不校验资产文件本体是否真的存在
- 不做 glb / png / 音频的包体和版权深校验
- 不做素材下载 / 打包 / 复制
- 不强制 LLM 一定输出 `asset_ref`，只提供上下文和偏好约束

### 2. 现状分析

当前系统已有：

- `product_brief` 可保留 `assets_library` 字段
- `creative_context_builder` 可承载多源上下文
- `spec_writer.md` 的 `asset_plan` 已支持 `asset_ref`

当前系统缺失：

- 没有读取 `assets_library/manifest.yaml` 的代码
- 没有把资产库摘要注入 LLM
- 没有回归样例说明相对路径该如何解析

### 3. 方案设计

整体思路：

- 新增 `src/assets_library.py`
  - 解析 manifest
  - 做轻量结构校验
  - 产出 `assets_context`
- `src/main.py`
  - 按 `input_brief_path` 的相对目录解析资产库路径
  - 成功时落盘 `assets_context.yaml`
- `src/creative_context_builder.py`
  - 把 `assets_context` 塞进 `creative_context`
- `src/spec_agent.py`
  - 若有 `assets_context`，在 user message 中显式注入

### 3.1 `assets_context` 结构

```yaml
enabled: true
source_path: /abs/path/assets_library/example/manifest.yaml
project: Mystic Quiz
style_hint: eastern_mystic
summary:
  total_assets: 5
  by_type:
    2d_image: 2
    ui_element: 2
    sfx: 1
  reusable_asset_ids:
    - IMG_BG_FOG
    - UI_CARD_RESULT
    - SFX_REVEAL
items:
  - id: IMG_BG_FOG
    type: 2d_image
    description: soft ink fog background
    size_kb: 180
    tags: [mystic, eastern]
```

设计原则：

- 不把整个 manifest 原样塞给模型，避免 prompt 过长
- 只保留高价值字段：`id / type / description / size_kb / tags / rights`
- `items` 只截取前若干条代表性资产，剩余信息通过 `summary` 表达

### 3.2 路径解析规则

- 若 `product_brief.assets_library` 是相对路径
  - 相对 `input_brief_path` 所在目录解析
- 若是绝对路径
  - 直接使用

这样 `inputs/example_quiz_assets.yaml` 可安全写成：

```yaml
assets_library: "../assets_library/example_quiz/manifest.yaml"
```

### 3.3 LLM 注入策略

creative 阶段：

- 资产库是“复用约束”，优先级高于本地案例库，但不覆盖人工方向
- 可引导模型优先想“已有资产能玩什么”

spec 阶段：

- 若某项素材在资产库里存在，优先写 `source=reuse` 并填 `asset_ref`
- 若只是风格参考，可通过 `style_hint` 约束生成类素材描述

### 4. 实施计划

1. 新增 `assets_library.py`
2. 改 `main.py` 自动加载并落盘 `assets_context`
3. 改 `creative_context_builder.py` / `creative_agent.py`
4. 改 `spec_agent.py` / `prompts/spec_writer.md`
5. 增加样例 manifest、样例 input、单测与回归文档

### 5. 风险与边界

风险：

- manifest 字段可能不齐
  - 缓解：轻量兼容，缺省字段用 `None`
- 资产库太大导致 prompt 过长
  - 缓解：只注入摘要 + 截断后的代表项
- 仅靠摘要，LLM 不一定总能正确选 `asset_ref`
  - 缓解：本阶段目标只是“可感知”，不是“强约束命中”

边界：

- 真正的“asset_ref 必须存在”硬校验留到素材处理阶段
