# Stage B4 · 创意输入层升级（三源融合：本地案例库 + 联网搜索 + 人工方向）· 方案设计

- **日期**：2026-04-22
- **关联 PRD**：`docs/prds/2026-04-20-playmaker-v1.1.md`（模块 ① 创意生成）
- **关联现状**：
  - 当前创意输入只来自 `product_brief + config/cases_library.yaml`
  - 当前主入口：`src/main.py`
  - 当前创意生成：`src/creative_agent.py`

## 1. 背景与目标

当前 `creative_agent` 的灵感来源只有本地案例库。这个设计在 MVP 早期是合理的，因为：

- 不依赖联网，稳定可跑
- 案例格式统一，prompt 易控
- 成本低，排错简单

但它也有明显上限：

1. **新鲜度不足**：本地案例库更新频率跟不上市场创意迭代
2. **输入刚性**：如果用户脑子里已经有一个“想要的方向”，当前 CLI 没地方显式注入
3. **趋势感缺失**：模型看不到“最近市场上正在跑什么”

本次目标是把创意输入从单一来源升级为“三源融合”：

1. **本地案例库**：稳定底座
2. **联网搜索结果**：补足新鲜度
3. **人工给定创意方向**：最高优先级的业务意图

本次设计聚焦：

- 明确三种来源的**优先级**
- 设计一份统一的中间产物：`creative_context.yaml`
- 设计主入口 CLI 的最小扩展方案
- 明确哪些部分是本次先做，哪些延后

## 2. 需求对焦结论

- **目标**：让 `creative_agent` 在保持本地可跑的前提下，同时接收“人工方向”和“联网补充案例”，提升创意新鲜度和可控性
- **验收标准**：
  - 用户可以不给任何附加输入，沿用当前老流程
  - 用户可以通过 CLI 额外传入一段人工创意方向
  - 系统可以在可选情况下生成一份结构化 `creative_context.yaml`
  - `creative_agent` 改为吃 `creative_context`，而不是直接吃裸的 `cases_library`
- **不做**：
  - 不做自动网页抓取登录态平台
  - 不做大规模广告素材数据库
  - 不做真正的检索排序模型/RAG 向量库
- **待定**：
  - 联网搜索具体接哪个站点/API
  - 搜索结果是直接网页摘要，还是先进入人工筛选

## 3. 现状分析

当前数据流如下：

```text
product_brief
    + cases_library.yaml
        ↓
  creative_agent
        ↓
creative_proposals.md / .yaml
```

当前关键限制：

### 3.1 `src/main.py` 无法承接附加创意输入

目前主入口只接受：

- `input`
- `--proposal`
- `--no-preview`
- `--provider`
- `--code-provider`

没有：

- `--creative-direction`
- `--creative-direction-file`
- `--search-web`

### 3.2 `creative_agent` 直接吃“原始案例库”

`src/creative_agent.py` 目前的 `_build_user_message()` 直接把：

- 归一化后的 `product_brief`
- 本地 `cases_library`

拼进 prompt。

这意味着：

- 人工方向没有优先级入口
- 联网结果如果要接入，只能粗暴地继续往 prompt 里堆
- 无法回放“这一轮创意到底受什么输入影响”

### 3.3 缺少“创意输入层”的结构化中间产物

现在 `creative_proposals.*` 已经是成熟的阶段产物，但在它之前并没有一个标准化的“创意上下文包”。

结果是：

- 创意源头不可追踪
- 无法复盘哪类输入最有效
- 后续如果想引入检索/RAG，会直接把 `creative_agent` 搞乱

## 4. 设计原则

### 4.1 三源不是平铺，而是分层

三种来源必须有优先级，不然模型会被噪音淹没。

建议优先级：

1. **人工方向**：最高优先级，代表用户明确想法
2. **联网搜索结果**：第二优先级，代表市场新鲜样本
3. **本地案例库**：第三优先级，代表稳定底座

### 4.2 `creative_agent` 不直接面对“原始搜索结果”

联网结果不能原样塞给模型。必须先做摘要、去噪和结构化，否则：

- prompt 会迅速膨胀
- 不同网页质量参差不齐
- 模型容易被表面词汇带偏

### 4.3 引入统一中间产物：`creative_context.yaml`

这一步是本次设计的核心。之后无论：

- 只用本地库
- 本地 + 人工方向
- 本地 + 联网 + 人工方向

最终都先汇成同一种结构，再喂给 `creative_agent`。

## 5. 方案设计

## 5.1 总体结构

升级后的数据流：

```text
product_brief
    + local cases_library
    + optional human direction
    + optional web findings
        ↓
creative_context_builder   （新增）
        ↓
creative_context.yaml      （新增中间产物）
        ↓
creative_agent
        ↓
creative_proposals.md / .yaml
```

## 5.2 新增中间产物：`creative_context.yaml`

建议格式：

```yaml
product_brief_summary:
  category: "工具"
  sub_category: "命理玄学测评"
  target_audience: "22-40 岁女性，都市白领，玄学爱好者"
  emotion_tone:
    - "神秘感"
    - "窥探自我"
    - "社交分享欲"
  size_tier: "standard_5mb"

human_direction:
  enabled: true
  bullets:
    - "不要做传统玄学擦边，要更像社交传播型人格测试"
    - "至少 1 套方案要有截图分享冲动"

web_findings:
  enabled: true
  query: "playable ads personality quiz tarot mbti"
  items:
    - title: "某条广告摘要"
      source_url: "https://..."
      reusable_pattern: "3-6 题选择 → 结果卡片 → CTA"
      notes: "适合测评类产品"
    - title: "某条广告摘要"
      source_url: "https://..."
      reusable_pattern: "拖拽归位 → 整洁治愈 → CTA"
      notes: "适合女性向整理题材"

local_cases:
  enabled: true
  selected_case_ids:
    - "case_017"
    - "case_019"
    - "case_002"
  items:
    - id: "case_017"
      playstyle: "..."
      emotion_tone: ["..."]
      trend_status: "emerging"
    - id: "case_019"
      playstyle: "..."
      emotion_tone: ["..."]
      trend_status: "stable"

fusion_policy:
  priority_order:
    - "human_direction"
    - "web_findings"
    - "local_cases"
  notes:
    - "人工方向是硬约束，不能被案例覆盖"
    - "联网结果仅作灵感参考，不是必须复刻"
```

这样有几个好处：

- 可回放：后续看到 `creative_proposals.yaml`，能反查这轮受什么输入影响
- 可裁剪：没有联网时，把 `web_findings.enabled=false` 即可
- 可演进：以后接 RAG/检索/人工审核都不用大改 `creative_agent`

## 5.3 新增模块：`creative_context_builder`

建议新增 `src/creative_context_builder.py`，职责是：

1. 读取并摘要 `product_brief`
2. 读取本地案例库，筛出“最值得给本轮看的少量案例”
3. 合并人工方向
4. 合并联网搜索结果摘要
5. 输出 `creative_context.yaml`

### 输入

- `product_brief`
- `cases_library`
- `human_direction`（可空）
- `web_findings`（可空）

### 输出

- `creative_context` dict
- 落盘到：`outputs/<ts>/creative_context.yaml`

## 5.4 `creative_agent` 的改法

当前：

```python
generate_proposals(product_brief, cases_library, output_dir)
```

建议改成：

```python
generate_proposals(product_brief, creative_context, output_dir)
```

或者为兼容老调用，保留双入口：

```python
generate_proposals(
    product_brief,
    cases_library=None,
    creative_context=None,
    output_dir=...
)
```

优先级：

- 如果传了 `creative_context`，就走新逻辑
- 否则退回旧逻辑

### prompt 输入结构建议

不要把 `creative_context.yaml` 整个无脑塞进去，而是分成 3 段显式告诉模型：

1. **人工方向（硬约束）**
2. **联网灵感（近期参考）**
3. **本地案例（稳定底座）**

这样模型更容易理解“谁优先，谁只是参考”。

## 5.5 主入口 CLI 设计

在 `src/main.py` 增加以下可选参数：

```bash
python -m src.main inputs/example_quiz.yaml \
  --creative-direction "不要做命理擦边，要更像社交传播型人格测试" \
  --search-web
```

建议最小参数集：

- `--creative-direction`
  - 单行文本
  - 适合快速给一句方向

- `--creative-direction-file`
  - 指向 `.md` / `.txt`
  - 适合较长的人工创意说明

- `--search-web`
  - 布尔开关
  - 打开后才触发联网搜索

- `--search-query`
  - 可选，覆盖默认搜索 query
  - 不传则由 `product_brief` 自动生成默认 query

## 5.6 联网搜索策略（本次先设计，不强实现）

联网搜索不建议一上来做成“全自动抓很多网页”。建议分三层演进：

### 阶段 1：最小可用

- 根据 brief 生成 1-2 条 query
- 搜 5-8 条结果
- 人工或脚本摘要成 2-4 条 `web_findings`
- 放进 `creative_context.yaml`

### 阶段 2：半自动结构化

- 自动摘要网页
- 自动提取：
  - hook
  - playstyle
  - emotion
  - CTA
  - 可复用 pattern

### 阶段 3：检索/RAG 化

- 搜索结果和本地案例一起入统一检索层
- 用检索召回，而不是每次硬搜网页

## 5.7 本地案例库的角色变化

升级后，本地案例库不再是“唯一灵感来源”，而是：

- 稳定底座
- 去噪的高质量参考
- 在无网环境下的降级路径

因此建议未来增加一个“案例筛选”步骤，而不是每次全量塞 19 个案例。

最小策略：

- 按 `product_brief.category/sub_category/emotion_tone`
- 再按 `trend_status`
- 选 Top 3~5 条进入 `creative_context.local_cases.items`

## 6. 备选方案

### 方案 A：继续直接把 3 种来源硬塞进 `creative_agent` prompt

- ✅ 实现最快
- ❌ 很快失控，prompt 会越来越长
- ❌ 无法回放和复盘
- ❌ 联网结果质量差时会污染整个生成

### 方案 B：先做 `creative_context_builder`，再改 `creative_agent`（采用）

- ✅ 结构清晰
- ✅ 便于演进和测试
- ✅ 兼容“无网 / 只人工 / 只本地”的多种路径
- ❌ 要多一个中间模块和产物

## 7. 本次建议落地范围

为了不一次性把复杂度拉太高，建议按两步走：

### Step 1：先落地“人工方向 + creative_context”

本次真正先做：

- `--creative-direction`
- `--creative-direction-file`
- `creative_context_builder`
- `creative_context.yaml`
- `creative_agent` 支持新输入

不做联网搜索实现，只把接口留好。

### Step 2：再接入联网搜索

下一步再做：

- `--search-web`
- 搜索 query 生成
- 网页摘要进 `web_findings`

这样风险更可控。

## 8. 风险与边界

### 风险 1：联网结果噪音太大

缓解：

- 不直接把网页原文塞给模型
- 必须先摘要和结构化

### 风险 2：人工方向与案例冲突

缓解：

- 在 `fusion_policy.priority_order` 中把人工方向设为最高优先级
- prompt 里明确写“人工方向是硬约束”

### 风险 3：prompt 长度继续膨胀

缓解：

- 本地案例库从“全量注入”改成“筛 3~5 条”
- 联网结果只保留 2~4 条摘要

### 风险 4：没有联网时流程退化

缓解：

- `creative_context_builder` 默认支持无网
- `web_findings.enabled=false` 时流程仍可跑通

## 9. 结论

推荐采用：

- **架构上**：新增 `creative_context_builder` + `creative_context.yaml`
- **优先级上**：人工方向 > 联网搜索结果 > 本地案例库
- **实施顺序上**：先做“人工方向 + creative_context”，再做联网搜索

这能在不破坏现有 Stage A 主链路的前提下，把创意输入从“单源 prompt 堆料”升级为“可控、可追踪、可演进的输入层”。
