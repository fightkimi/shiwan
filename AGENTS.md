# 项目说明：试玩广告创意生成 Agent 工具

## 项目背景

这是一个 MVP 阶段的 Python 命令行工具，目标是为游戏厂商生成试玩广告（Playable Ads）的创意方案和设计文档。试玩广告是 YouTube 等平台上的贴片广告，用户点击后会进入一段 60 秒的可玩切片，玩得意犹未尽就会下载真实游戏。

**关键认知**：试玩广告的创意和被投游戏的玩法无关，只和情绪调性相关。一个 SLG 的广告可以是"救小人"玩法，一个放置类游戏的广告可以是"拔栓扔雷"，只要情绪对路。

## 当前阶段

MVP v0.1（Demo Maker）。这是整个产品愿景的第一段。

**做什么**：
- 输入产品画像 → 创意 Agent 产出 3 套创意方案
- 人工选定一套 → 设计文档 Agent 产出详细可玩切片设计文档
- 同时生成静态 HTML 预览页用于可视化展示

**不做什么**：
- 不生成可运行的 H5 游戏
- 不生成美术素材
- 不做图形界面
- 不接广告平台 API

## 技术栈

- 语言：Python 3.9+
- LLM：MiniMax API（OpenAI 兼容格式，通过 openai SDK 调用）
- 配置：YAML（PyYAML）、环境变量（python-dotenv）
- 模板：Jinja2（用于预览页生成）
- 不使用任何 Web 框架、数据库、Agent 框架

## 项目结构

```
playable-ads-agent/
├── .env                         # API key（不提交到 git）
├── .env.example                 # 环境变量模板
├── README.md                    # 项目说明
├── AGENTS.md                    # Codex 全局上下文（本文件）
├── requirements.txt             # Python 依赖
├── DEVLOG.md                    # 开发日志
│
├── config/                      # 配置文件
│   ├── cases_library.yaml       # 爆款案例库（20-30 个结构化案例）
│   ├── style_packs.yaml         # 美术风格包配置（阶段 A 仅参考）
│   └── templates.yaml           # 玩法模板清单（阶段 A 仅参考）
│
├── prompts/                     # Prompt 独立管理，便于迭代
│   ├── creative_director.md     # 创意策划 Agent
│   ├── spec_writer.md           # 设计文档 Agent
│   └── preview_designer.md      # 预览页 Agent
│
├── src/                         # 源代码
│   ├── __init__.py
│   ├── main.py                  # 命令行入口
│   ├── llm_client.py            # Codex API 封装
│   ├── creative_agent.py        # 创意策划 Agent
│   ├── spec_agent.py            # 设计文档 Agent
│   ├── preview_agent.py         # 预览页 Agent
│   └── utils.py                 # 工具函数
│
├── inputs/                      # 用户输入的产品画像文件
│   ├── example_slg.yaml         # SLG 品类示例
│   ├── example_casual.yaml      # 休闲品类示例
│   └── example_idle.yaml        # 放置品类示例
│
├── outputs/                     # 每次运行的输出（按时间戳分目录）
│   └── {YYYYMMDD_HHMMSS}/
│       ├── input_snapshot.yaml
│       ├── creative_proposals.md
│       ├── playable_spec_001.md
│       └── preview.html
│
└── tests/
    └── test_smoke.py
```

## 关键文件说明

- `src/llm_client.py`：Codex API 的封装，所有 Agent 都通过它调用 LLM
- `src/creative_agent.py`：创意策划 Agent，产出 3 套创意方案
- `src/spec_agent.py`：设计文档 Agent，产出详细的可玩切片规格文档
- `src/preview_agent.py`：预览页 Agent，产出可视化 HTML 预览
- `src/main.py`：命令行入口，串联所有 Agent
- `prompts/`：所有 Prompt 文件，独立管理便于迭代
- `config/cases_library.yaml`：爆款案例库，创意 Agent 的核心参考材料
- `inputs/`：产品画像示例
- `outputs/{时间戳}/`：每次运行的产出物

## 代码风格偏好

- 所有代码都要有清晰的中文注释，因为开发者是 PM 出身、非专业程序员
- 函数和模块要有 docstring 说明用途、参数、返回值
- 错误处理要清晰，异常信息要让非开发者也能看懂
- 不追求"最佳实践"或"优雅代码"，优先追求"能跑、能读、能改"
- 每个核心模块都要有 `if __name__ == "__main__"` 测试块，方便单独运行验证
- 文件名、变量名用英文，但所有面向用户的字符串（打印、日志、错误信息）都用中文

## Prompt 工程偏好

- Prompt 都用中文写
- Prompt 文件独立保存在 `prompts/` 目录，不要硬编码到代码中
- 修改 prompt 时不需要改代码，直接编辑 `prompts/` 下的文件
- Prompt 的迭代是常态，允许频繁修改

## 目标产出物

每次运行 main.py 应该产出 4 个文件：
1. `outputs/{时间戳}/input_snapshot.yaml` — 本次输入的快照
2. `outputs/{时间戳}/creative_proposals.md` — 3 套创意方案
3. `outputs/{时间戳}/playable_spec_{编号}.md` — 选定方案的详细设计文档
4. `outputs/{时间戳}/preview.html` — 可视化预览页

## 给 Codex 的协作指南

- 当我让你"实现某个 Agent"时，请先读取对应的 `prompts/` 文件，理解 Agent 的输入输出契约
- 当我让你"修改 prompt"时，请只改 `prompts/` 下的文件，不要碰代码
- 当我说"跑一下测试"时，请先确认虚拟环境已激活，然后运行对应模块的 `__main__` 测试块
- 当代码报错时，请先用清晰的中文向我解释错误原因，再提出修复方案
- 当你发现项目结构和这个文件描述的不一致时，请先告诉我，不要自己改

## 当前进度

- [x] 任务 0：环境准备
- [x] 任务 1：项目骨架初始化 + AGENTS.md
- [x] 任务 2：LLM 客户端封装（MiniMax-M2.7-highspeed，含 `<think>` 剥离 + 空内容兜底）
- [x] 任务 3：案例库采集与结构化（16 个案例，含 trend_status 维度：trending / stable / saturated / emerging）
- [x] 任务 4：创意策划 Agent 的 Prompt 设计（含黑名单、反锚定、情绪→非战争载体映射、包体预算目标导向）
- [x] 任务 5：创意策划 Agent 的代码实现（Markdown + YAML sidecar 双输出，默认剥离 `core_gameplay_tags` / `references` / `notes` 等锚定字段）
- [x] 任务 6：设计文档 Agent（14 节表格化结构、资产 ID 体系 UI/ART/3D/FX/SFX/BGM、包体 80-95% 预算约束、纠偏段落后处理）
- [x] 任务 7：预览页 Agent（单文件自包含 HTML，纯 CSS/SVG，0 外链）
- [x] 任务 8：主入口整合（`python -m src.main` 端到端管道，时间戳归档，支持交互式 / 命令行选方案、`--no-preview` 跳过预览）
- [x] 任务 9：冒烟测试（`python -m tests.test_smoke [--last-run]`）
- [x] 任务 10：阶段 A 尾巴清理（2026-04-20，对齐 PlayMaker PRD v1.0）
  - `docs/` 目录建立，PRD 入库到 `docs/prds/2026-04-18-playmaker-v1.md`
  - 差距分析归档：`docs/decisions/2026-04-20-stage-a-vs-prd-gap.md`
  - 方案 + 计划：`docs/specs/2026-04-20-stage-a-tail-cleanup.md` / `docs/plans/2026-04-20-stage-a-tail-cleanup-plan.md`
  - 产品画像 Schema 兼容层：`utils.normalize_product_brief()`，新旧 YAML 都能跑
  - `inputs/example_slg.yaml` 按 PRD 5.3 重写，旧版备份为 `example_slg_legacy.yaml`
  - 设计文档 Agent 新增机器可读产出：`playable_config.json`（模块 ② Part B）
  - 冒烟测试扩充 + 回归用例文档：`docs/tests/stage-a-tail-cleanup.md`
- [x] 任务 11：PRD 升级 v1.1 + 架构决策归档（2026-04-20）
  - **当前真相源**：`docs/prds/2026-04-20-playmaker-v1.1.md`（PRD v1.1，v1.0 保留作历史参考）
  - v1.1 主要变更：3D 资产路线 + 引擎双轨（Phaser 3 / PlayCanvas）+ 分层代码生成管线 + 多 LLM Provider 抽象层
  - 三份架构决策归档到 `docs/decisions/`：
    - `2026-04-20-3d-asset-strategy.md`：AI 生成 2D + 用户上传 3D + 预设库三路资产来源
    - `2026-04-20-code-generation-architecture.md`：6 步流水线，确定性脚本为主 + LLM 限定环节（L1/L2/L3）
    - `2026-04-20-multi-provider-llm-strategy.md`：Provider 抽象 + 能力分级，默认全部绑定 MiniMax
  - 模板矩阵增补 `TPL_QUIZ_HTML`：纯 HTML/CSS 测评互动类（MBTI / 命理 / 恋爱人格），案例库新增 case_017-019
- [x] 任务 12：Stage B1 · LLM Provider 抽象层（2026-04-21，方案 B：仅落地 MiniMax）
  - 方案 + 计划：`docs/specs/2026-04-20-stage-b1-llm-provider-abstraction.md` / `docs/plans/2026-04-20-stage-b1-llm-provider-plan.md`
  - 新增 `config/llm_providers.yaml`：4 家 provider 声明 + 5 个 agent 绑定 + 预算闸门
  - 新增 `src/llm_providers/` 模块：`base.py`（ABC + UsageStats）、`registry.py`（get_provider + 全局 override + 实例缓存）、`minimax.py`（迁移 `<think>` 剥离 + 重试 + usage 累计）
  - `src/llm_client.py` 改造为向后兼容 shim，阶段 A 三个 agent 零改动仍能跑
  - CLI 新增 `--provider` / `--code-provider`，运行结束打印 LLM 用量 + 超预算 warn
  - 冒烟测试扩充（32 项全绿）+ 回归用例：`docs/tests/stage-b1-llm-provider.md`
  - 端到端跑通：`python -m src.main inputs/example_slg.yaml --proposal P001 --no-preview`，~$0.02/run
  - Kimi/Doubao/Codex adapter 推迟（方案 B）——架构已开放，需要时挂文件即可
- [x] 任务 13：Stage B2 · TPL_QUIZ_HTML 代码生成管线（2026-04-21）
  - 方案 + 计划：`docs/specs/2026-04-21-stage-b2-tpl-quiz-html.md` / `docs/plans/2026-04-21-stage-b2-tpl-quiz-html-plan.md`
  - 新增模板骨架 `templates/TPL_QUIZ_HTML/`：`manifest.yaml`（slots + params schema）+ `skeleton/index.html.j2`（开场/答题/结果三屏 + 内联 CSS/JS）+ `fixtures/sample_slots.json`
  - 新增代码生成管线 `src/builders/`：`template_picker`（按 id 定位）→ `slot_filler`（LLM L2 填槽，调 `code_customizer` 绑定的 MiniMax）→ `param_injector`（Jinja2 StrictUndefined 渲染）→ `html_packer`（单文件输出 + 包体校验）→ `pipeline.build_playable()` 串联
  - 新增 Prompt：`prompts/slot_filler_quiz.md`（测评类文案填槽，第二人称 / 无对错选项 / tag 一致性 / 长度约束）
  - 新增 CLI 入口：`python -m src.build <config.json> [--creative <yaml>] [--output <dir>] [--use-fixtures] [--code-provider <name>]`
  - Prompt & 冒烟扩充：`spec_writer.md` 的 `template_id` 枚举加 `TPL_QUIZ_HTML`；冒烟 REQUIRED_FILES 加 7 个新文件（37 项全绿）
  - 回归用例：`docs/tests/stage-b2-tpl-quiz-html.md`（纯渲染 / 确定性管线 / LLM 端到端 / --use-fixtures / 包体超限 / 冒烟 6 个用例）
  - 端到端跑通：`python -m src.build .../playable_config.json`，产物 ~13KB HTML，单次开销 ~$0.002（slot_filler 单步）
  - 范围外（延后）：其他 5 个模板实现、QA/Fixer L3、assets_library 集成、包体压缩/minify

## 已知遗留问题

- **创意 Agent "反锚定"稳定性**：产品画像为 SLG 战争策略时，有概率生成末日/废墟题材。目前已通过剥离锚定字段、黑名单、情绪映射表等手段缓解，但温度 0.8 下仍有变异。后续迭代方向：把反锚定从 prompt 约束升级为**输出后校验 + 自动重试**
- **spec Agent 偶尔残留"加料纠偏"段落**：已加后处理清理（`_postprocess_size_budget`），未来出现新残留模式时可在此函数补正则
