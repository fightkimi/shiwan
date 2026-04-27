# Stage B2 · TPL_QUIZ_HTML 模板 + 代码生成骨架 · 方案设计

- **日期**：2026-04-21
- **关联 PRD**：`docs/prds/2026-04-20-playmaker-v1.1.md`（第 8 章模块 ④、第 6.3 节 TPL_QUIZ_HTML）
- **关联决策**：`docs/decisions/2026-04-20-code-generation-architecture.md`

## 背景与动机

阶段 A 已经打通"创意 → 设计文档 + `playable_config.json`"。但 `playable_config.json` 目前没有任何下游——它只是一份描述，没人读。

Stage B2 目标：**把 `playable_config.json` 真正变成可跑的 HTML 切片**，完成 PRD 第 8 章描述的"分层代码生成流水线"的第一个端到端切片。

- **提出方**：Stage B 路线图 B2 里程碑
- **约束**：
  - 单文件自包含 HTML（可被打开即跑）
  - 包体 ≤ 1MB（TPL_QUIZ_HTML 是最轻一档）
  - LLM 只在必要环节出手（步骤 ④ 逻辑/文案定制），其余确定性脚本
  - 不破坏阶段 A 任何产出

## 现状分析

```
creative_agent → spec_agent → playable_config.json  ❌ 无下游
                           → playable_spec_<ID>.md
                           → preview.html（阶段 A 的静态展示页，和可玩切片无关）
```

痛点：
1. `playable_config.json` 的 `template_id` 只能取 `TPL_TAP/DRAG/SWIPE/DRAW/CHOICE`，**缺 `TPL_QUIZ_HTML`**
2. 没有模板库（`templates/` 目录不存在）
3. 没有把 config 渲染成 HTML 的代码

## 为什么选 TPL_QUIZ_HTML 作为第一个模板

| 候选 | 引擎依赖 | 包体 | 代码生成复杂度 | 打通价值 |
|---|---|---|---|---|
| TPL_TAP_2D | Phaser 3 | 3-5MB | 高（要处理精灵/场景/资源加载）| 中 |
| **TPL_QUIZ_HTML** | **无** | **≤1MB** | **极低（纯 HTML）** | **高（作为第一块试金石）** |
| TPL_DRAG_2D | Phaser 3 | 3-5MB | 高 | 中 |

结论：TPL_QUIZ_HTML 是**最小可验证切片**——跑通它意味着整条"config → 跑动的广告"链路打通，代价最小。

## 调研与备选方案

### 方案 A：LLM 一口气生成整个 index.html
- ✅ 实现最简单
- ❌ 不稳定、不可回归、包体失控
- ❌ 违背"分层流水线"的决策

### 方案 B：纯模板渲染（Jinja2 + config.json），不动 LLM
- ✅ 100% 确定性
- ❌ 每条广告的文案、题目、结果都需要人工/创意 Agent 产出——可行但会让创意 Agent 负担过重
- ❌ 无法体现 PRD 里"LLM 做 L2 代码/内容生成"的架构

### 方案 C（采用）：分层流水线 · 确定性骨架 + LLM 填槽
- **确定性部分**（Python 脚本）：
  1. 读 `playable_config.json` → 定位模板目录 → 复制骨架
  2. 把 `config.params` 注入 Jinja2 变量
  3. 打包为单文件 HTML
- **LLM 部分**（L2 单轮）：
  - 给定创意方案 + 模板 slot schema → 生成具体题目/选项/结果文案
  - 产出严格 JSON 格式，塞回 `playable_config.slots`
- ✅ 85% 路径确定，15% LLM，架构符合决策文档

## 决策

采用**方案 C**。Stage B2 本次落地的范围：

1. **模板库骨架**：`templates/TPL_QUIZ_HTML/` 单模板
2. **构建管线**（`src/builders/`）：4 步确定性 + 1 步 LLM 填槽
3. **新增 CLI 入口**：`python -m src.build <config.json> [--creative <yaml>]` → 产出 `playable.html`
4. **prompt 修正**：`spec_writer.md` 的 `template_id` 枚举加 `TPL_QUIZ_HTML`
5. **smoke 校验更新**：`tests/test_smoke.py` 的 `valid_tpl` 集合加 `TPL_QUIZ_HTML`

### 不在本次范围

- 其他模板（TPL_TAP_2D 等 Phaser/PlayCanvas 模板）延后到 B3+
- 步骤 ⑥ QA 修复（L3 多轮 agentic）延后到 B5
- 资产管线（assets_library）延后到 B3
- 打包优化（压缩、CDN 分离）延后

## 技术方案

### 目录结构变更

```
templates/                          # 新增
  TPL_QUIZ_HTML/
    manifest.yaml                   # 模板元信息（引擎、槽位、默认值）
    skeleton/
      index.html.j2                 # Jinja2 模板：HTML 骨架 + 占位槽位
    README.md                       # 模板使用说明

src/builders/                       # 新增
  __init__.py
  pipeline.py                       # build_playable(config_path) 主函数
  template_picker.py                # Step 1：按 template_id 定位模板
  slot_filler.py                    # Step 2：调 LLM L2 填充 slots
  param_injector.py                 # Step 3：Jinja2 渲染
  html_packer.py                    # Step 4：inline 所有 CSS/JS，产出单文件

src/build.py                        # 新 CLI 入口
prompts/slot_filler_quiz.md         # L2 填槽 prompt
```

### `manifest.yaml`（TPL_QUIZ_HTML）

```yaml
template:
  id: TPL_QUIZ_HTML
  engine: html_css_js       # 无引擎依赖
  version: 0.1.0
  max_size_mb: 1.0

slots:
  title:
    type: string
    description: 开场标题（钩子）
    example: "你是 4% 稀有人格吗？"
  subtitle:
    type: string
    description: 开场副标题（半句话）
    example: "连 MBTI 都测不出的隐藏人格"
  questions:
    type: list
    min_count: 5
    max_count: 10
    item_schema:
      text: { type: string }       # 题目
      options:                     # 2-4 选项
        type: list
        items:
          label: { type: string }  # 选项文字
          tag: { type: string }    # 归类标签（用于算结果）
  results:
    type: list
    description: 最终人格结果（按 tag 累加最多的归属）
    min_count: 2
    item_schema:
      tag: { type: string }
      name: { type: string }       # 人格名
      description: { type: string } # 一段解读
      rarity: { type: string }     # 稀有度
  cta:
    type: object
    item_schema:
      text: { type: string }
      url: { type: string }
      
params:
  primary_color: "#4a5568"
  accent_color: "#667eea"
  background_style: "morandi"      # morandi / dark / pastel
```

### `index.html.j2`（骨架示意）

```html
<!DOCTYPE html>
<html lang="zh">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{{ slots.title }}</title>
  <style>
    /* 全部内联，使用 {{ params.primary_color }} 等变量 */
  </style>
</head>
<body>
  <div id="app">
    <!-- 开场页 / 问题页 / 结果页 · 纯 DOM 切换 -->
  </div>
  <script>
    // 题目和结果内联为 JSON
    const QUIZ = {{ slots | tojson }};
    // 计分逻辑 + 页面切换
  </script>
</body>
</html>
```

### 构建流水线

```
playable_config.json (阶段 A 产出)
        │
        ├── Step 1: template_picker
        │   定位 templates/TPL_QUIZ_HTML/
        │
        ├── Step 2: slot_filler (LLM L2)
        │   输入：creative_proposals.yaml 选定的 proposal + manifest.slots schema
        │   输出：填好的 slots（questions/options/results 文案）
        │   调用：get_provider("code_customizer").chat(...)
        │
        ├── Step 3: param_injector
        │   Jinja2 把 slots + params 注入 index.html.j2
        │
        └── Step 4: html_packer
            单文件 HTML 输出到 outputs/<ts>/playable.html
            校验包体 ≤ 1MB
```

### CLI 设计

```bash
# 独立跑构建（从已有 config 出发）
python -m src.build outputs/20260421_141442/playable_config.json

# 端到端跑完再自动构建（未来 main.py 集成）
python -m src.main inputs/example_slg.yaml --proposal P001 --build
```

本次 B2 仅做**独立 `src.build` 入口**，`--build` 集成推迟——避免一次改动面太大。

### L2 填槽 prompt 要点

- 输入：创意方案全文 + manifest.slots schema + 目标包体上限
- 强约束 JSON 输出（可复用 spec_agent 的 `---CONFIG-JSON---` 分隔符模式）
- 题目要击中创意方案的情绪调性，选项之间要有区分度但不能有"明显对错"
- 结果文案要"像在说自己"，避免通用鸡汤
- 失败降级：如果 JSON 坏，直接抛错（B2 阶段不做重试 / 自动修复，留到 B5）

## 取舍与风险

**放弃**：
- 端到端一次性打通（B2 先做独立 build 入口，main.py 集成放 B2.1）
- 多主题 / 多 visual_style（先写死一个 morandi 风格，后续按 params 扩展）
- 资产管线（QUIZ 不需要，留给有美术资产的模板）

**风险**：
- `index.html.j2` 的 HTML/CSS/JS 质量要过关——这是唯一的产品级代码，得花时间调——**缓解**：先调通一个参考实现，后续按 slot 改
- LLM 填槽不稳定，JSON 格式坏率——**缓解**：借鉴 spec_agent 的分隔符切分思路，带重试
- 模板骨架一旦定了，slot 接口就锁死——**缓解**：`manifest.yaml` 里带 `version` 字段，未来升级靠版本号

## 里程碑（见 plan）

1. 模板骨架 + manifest（核心产出：能打开跑的 index.html）
2. 确定性流水线（template_picker / param_injector / html_packer）
3. LLM 填槽 + prompt
4. `src.build` CLI
5. prompt/smoke 小改 + 回归用例
