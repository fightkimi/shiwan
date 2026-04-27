# 阶段 A 尾巴清理 · 方案设计

- 日期：2026-04-20
- 关联 PRD：`docs/prds/2026-04-18-playmaker-v1.md`
- 关联差距分析：`docs/decisions/2026-04-20-stage-a-vs-prd-gap.md`
- 状态：待执行

---

## 一、背景与动机

MVP v0.1 完成后，对照 PlayMaker PRD v1.0 发现两处硬缺口会阻塞阶段 B 启动：

1. 模块 ② 只产出了 Markdown 文档，缺机器可读的 `playable_config.json`
2. 产品画像字段命名和 PRD 5.3 不一致，`size_tier` 未枚举化

本方案定义补齐这两处缺口的最小改动方案，不做额外功能扩张。

## 二、现状分析

- `src/spec_agent.py` 当前只产出 `playable_spec_{ID}.md`
- `inputs/example_slg.yaml` 字段名是早期迭代的命名，和 PRD 5.3 不一致
- 后续模块 ④（代码生成 Agent）会直接读 `playable_config.json` 的 `template_id` + `params` + `slots`，无此文件无法启动

## 三、调研与备选方案

### `playable_config.json` 生成方式

**方案 A：spec Agent 一次调用，同时产出 Markdown + JSON（分隔符切分）**

- 调研：当前创意 Agent 已用此模式（`creative_proposals.md` + `creative_proposals.yaml` 同一次调用切出）
- 验证：存量代码跑通过，复用模式风险低
- 结论：可行，Token 成本增量 ~15%

**方案 B：新增独立 ExtractConfig Agent，基于已生成的 Markdown 提取 JSON**

- 调研：两次调用延迟翻倍，但可独立迭代 prompt
- 验证：未实测
- 结论：不适合当前阶段（没有 A 方案无法满足的硬需求）

**决策**：采用 **方案 A**，理由：
- 核心理由：复用验证过的模式，最快补齐硬缺口
- 取舍：放弃独立提取 Agent 的解耦性，换取开发速度
- 风险：如果 spec 模型偶尔漏吐 JSON，需要加校验和重试；这个风险在创意 Agent 上观察过，可接受

### 产品画像 Schema 对齐

**方案 A：破坏性重命名，旧 example 不再支持**

- 简单直接，但现有 `outputs/` 历史归档会断链

**方案 B：兼容层 loader，读入时把旧字段映射到新字段**

- 加一层 `_normalize_brief()`，保持旧 YAML 能跑
- PRD 用法按新字段写，内部统一后再传给 Agent

**决策**：采用 **方案 B**，理由：
- 核心理由：阶段 A 的 `outputs/` 归档还可能被人回顾，不能破坏性改
- 取舍：多一层 30 行的兼容代码，换历史档可读
- 风险：兼容层未来某天要下线，加 TODO 标注

## 四、技术方案

### 4.1 `playable_config.json` 产出

**修改文件**：`src/spec_agent.py`、`prompts/spec_writer.md`

**prompt 改造**：

在 `spec_writer.md` 末尾追加硬约束：

```
输出完 Markdown 之后，追加一个分隔线 `---CONFIG-JSON---`，
再吐出一段 ```json ... ``` 代码块，包含以下字段：

{
  "template_id": "TPL_TAP | TPL_DRAG | TPL_SWIPE | TPL_DRAW | TPL_CHOICE",
  "template_reason": "为什么选这个模板（一句话）",
  "params": {
    "duration_seconds": 60,
    "difficulty_curve": "easy_hard_easy | linear_up | peak_valley",
    "fail_design": "near_miss | hard_stop | soft_fail"
  },
  "slots": {
    "background_image": { "description": "...", "dimensions": "750x1334" },
    "game_objects": [ { "id": "obj_01", "description": "...", "dimensions": "120x120" } ],
    "ui_elements": [ ... ],
    "sfx": [ { "id": "sfx_01", "description": "...", "duration_sec": 1.2 } ],
    "bgm": { "description": "...", "duration_sec": 30 },
    "cta": { "text": "...", "style": { "bg_color": "...", "text_color": "..." } }
  },
  "size_budget": {
    "tier": "standard_5mb | premium_8mb",
    "code_kb": 350,
    "image_kb": 2800,
    "audio_kb": 800,
    "font_kb": 150,
    "buffer_kb": 900
  }
}
```

**代码改造**：

- `generate_spec()` 里切分返回内容：Markdown 部分写 `playable_spec_{ID}.md`，JSON 部分写 `playable_config.json`
- 找不到分隔符或 JSON 解析失败时：保留 md 输出，warn 并跳过 config（不 block 整个流程）
- 新增单元可测性：把切分逻辑抽成 `_split_spec_and_config(raw)`，便于后续加校验

### 4.2 产品画像 Schema 对齐

**修改文件**：`src/utils.py`（加 `normalize_product_brief()`）、`inputs/example_slg.yaml`（重写为 PRD 5.3 格式）

**字段映射表**：

| 新字段（PRD 5.3） | 旧字段 | 默认值 |
|---|---|---|
| `emotion_tone` | `emotion_selling_points` | — |
| `size_tier` | 从 `package_size_limit_mb` + `allow_premium_size` 推导 | `standard_5mb` |
| `style_preference` | `art_style_preference` | — |
| `prohibited_elements` | `forbidden_elements` | `[]` |
| `target_audience.tags` | `target_audience.player_mindset_tags` | — |
| `brand_colors` | 无 | `null` |
| `additional_notes` | `notes` | `""` |

**size_tier 推导规则**：

- `package_size_limit_mb <= 5` → `standard_5mb`
- `allow_premium_size: true` 或 `package_size_limit_mb > 5` → `premium_8mb`

**兼容层位置**：`src/utils.py::normalize_product_brief(raw)`，在 `main.py` 加载 YAML 后立即调用。

### 4.3 example_slg.yaml 改造

**改造策略**：

- 保留原文件为 `inputs/example_slg_legacy.yaml`（供回归测试使用）
- 新建 `inputs/example_slg.yaml` 用 PRD 5.3 格式

## 五、验收

- [ ] `python -m src.main inputs/example_slg.yaml --no-preview` 跑通
- [ ] 输出目录下同时有 `playable_spec_Pxxx.md` 和 `playable_config.json`
- [ ] `playable_config.json` 可被 `json.load()` 解析，含 `template_id` / `params` / `slots` / `size_budget`
- [ ] 兼容旧 schema：`python -m src.main inputs/example_slg_legacy.yaml --no-preview` 也能跑通
- [ ] `python -m tests.test_smoke --last-run` 通过
- [ ] 新增回归用例写入 `docs/tests/stage-a-tail-cleanup.md`

## 六、不做的事（防 scope creep）

- 不扩展案例库（留给 P1）
- 不生成 `demo_script.json`（留给模块 ④）
- 不做 RAG 检索（PRD 5.8 说 >50 案例再升级）
- 不改 creative Agent 的输出（只改 spec Agent）
- 不迁移历史 `outputs/` 归档
