# 项目说明：试玩广告创意生成 Agent 工具

## 项目背景

这是一个 MVP 阶段的 Python 命令行工具，目标是为游戏厂商生成试玩广告（Playable Ads）的创意方案和设计文档。试玩广告是 YouTube 等平台上的贴片广告，用户点击后会进入一段 60 秒的可玩切片，玩得意犹未尽就会下载真实游戏。

**关键认知**：试玩广告的创意和被投游戏的玩法无关，只和情绪调性相关。一个 SLG 的广告可以是"救小人"玩法，一个放置类游戏的广告可以是"拔栓扔雷"，只要情绪对路。

## 当前阶段

**Stage B13**（2026-04-23）。PRD v1.1 落地到本地工作台闭环。

**当前真相源**：`docs/prds/2026-04-20-playmaker-v1.1.md`

**做什么（现状）**：
- Stage A — 创意 + 设计文档：输入产品画像 → 创意 Agent 产出 3 套方案 → 选一套 → 设计文档 Agent 产出 `playable_spec_*.md` + `playable_config.json`（机器可读）+ `preview.html`
- Stage B — 可玩切片代码生成：`playable_config.json` → 素材编排（`asset_plan`）→ 模板挑选（TPL_QUIZ_HTML / TPL_DRAG）→ LLM 填槽（slot_filler）→ Jinja2 渲染 → 单文件 `playable.html`（data URI 内嵌素材）
- 素材闭环：`assets_library`（reuse）+ `presets/`（预设）+ SVG 占位生成器（pending_generate_2d 兜底）
- 本地工作台：`python -m src.workbench_server` 开 127.0.0.1 HTTP 服务，浏览器点按钮跑 Stage A / Stage B，iframe 预览 playable.html

**不做什么（MVP 边界）**：
- 不生成生产级美术素材（当前仅 SVG 占位 + 用户上传复用）
- 不做 3D 资产生成（PRD v1.1 决策：3D 走"用户上传"通道）
- 不做面向最终用户的 SaaS 产品界面（workbench 是开发者 / PM 的本地调试工具，不是产品）
- 不接广告平台 API / 不做投放
- 不做 QA/Fixer L3（Stage B14+，尚未启动）

## 技术栈

- **语言**：Python 3.9+
- **LLM Provider 抽象**：`src/llm_providers/`（BaseLLMProvider + registry，当前仅 MiniMax + Doubao adapter 落地）
  - 默认模型：`MiniMax-M2.7-highspeed`（OpenAI 兼容，经 openai SDK 调用；含 `<think>` 标签剥离）
  - 配置：`config/llm_providers.yaml`（agent ↔ provider 绑定 + 预算闸门）
- **配置**：YAML（PyYAML）、`.env`（python-dotenv）
- **模板**：Jinja2（StrictUndefined，Stage B 代码生成 + preview.html）
- **HTTP 服务**：Python 标准库 `http.server.ThreadingHTTPServer`（工作台专用，127.0.0.1 only，不引入 Flask/FastAPI）
- **测试**：pytest（`tests/` 下 14 个用例 + `tests/test_smoke.py` 冒烟）
- **不使用**：任何 Web 框架、数据库、Agent 框架（LangChain / CrewAI 等）、前端构建工具

## 项目结构（Stage B13 现状）

```
playable-ads-agent/
├── .env / .env.example / requirements.txt / README.md / CLAUDE.md
│
├── config/
│   ├── cases_library.yaml        # 爆款案例库（创意 Agent 参考）
│   ├── llm_providers.yaml        # LLM provider 声明 + agent 绑定（Stage B1）
│   ├── style_packs.yaml          # 美术风格包（阶段 A 参考）
│   └── templates.yaml            # 玩法模板清单（阶段 A 参考）
│
├── prompts/                      # 所有 Prompt 独立管理
│   ├── creative_director.md      # 创意 Agent
│   ├── spec_writer.md            # 设计文档 Agent
│   ├── preview_designer.md       # 预览页 Agent
│   ├── slot_filler_quiz.md       # TPL_QUIZ_HTML 填槽（Stage B2）
│   └── slot_filler_drag.md       # TPL_DRAG 填槽（Stage B3）
│
├── src/
│   ├── main.py                   # Stage A CLI 入口
│   ├── build.py                  # Stage B 代码生成 CLI（模板渲染）
│   ├── assets_build.py           # Stage B 素材编排 CLI（asset_plan → assets/manifest.json）
│   ├── assets_generate.py        # Stage B 占位生成 CLI（SVG 兜底）
│   ├── playable_build.py         # Stage B 一键 CLI（串联 assets + generate + build）
│   ├── workbench_server.py       # 本地工作台 HTTP 服务（Stage B13）
│   ├── workbench_static/
│   │   └── index.html            # 工作台单页 UI（独立文件便于迭代）
│   │
│   ├── creative_agent.py / spec_agent.py / preview_agent.py  # 三个 LLM Agent
│   ├── creative_context_builder.py  # 人工方向 + 案例 + assets 融合（Stage B4）
│   ├── asset_plan_builder.py        # asset_plan 契约归一化（Stage B5）
│   ├── assets_library.py            # 用户 assets_library 加载（Stage B6）
│   ├── assets_pipeline.py           # asset_plan → assets/manifest.json（Stage B7）
│   ├── presets_library.py           # 仓库 presets/ 预设接入（Stage B8）
│   ├── assets_generator.py          # generation_tasks.json → SVG（Stage B10）
│   ├── playable_pipeline.py         # 一键管线串联（Stage B12）
│   ├── llm_client.py                # 向后兼容 shim（转发到 llm_providers）
│   ├── utils.py
│   │
│   ├── llm_providers/               # LLM Provider 抽象（Stage B1）
│   │   ├── base.py / registry.py / minimax.py / doubao.py
│   │
│   └── builders/                    # Stage B 代码生成管线（Stage B2/B3/B11）
│       ├── template_picker.py       # 按 template_id 定位模板
│       ├── slot_filler.py           # LLM L2 填槽（quiz / drag 路由）
│       ├── param_injector.py        # Jinja2 StrictUndefined 渲染
│       ├── asset_injector.py        # assets/manifest.json → 模板素材注入
│       ├── html_packer.py           # 单文件输出 + 包体校验
│       └── pipeline.py              # build_playable() 串联
│
├── templates/                    # HTML 模板骨架（Stage B2+）
│   ├── TPL_QUIZ_HTML/            # 测评类（MBTI / 命理 / 恋爱人格）
│   │   ├── manifest.yaml / skeleton/index.html.j2 / fixtures/sample_slots.json
│   └── TPL_DRAG/                 # 拖拽归位类
│       ├── manifest.yaml / skeleton/index.html.j2 / fixtures/sample_slots.json
│
├── assets_library/               # 用户上传的可复用素材示例
│   └── example_quiz/manifest.yaml
│
├── presets/                      # 仓库内置预设素材（Stage B8）
│   ├── manifest.yaml
│   ├── audio/ / fonts/ / images/
│
├── inputs/                       # 产品画像示例
│   ├── example_slg.yaml / example_quiz_assets.yaml / ...
│
├── outputs/{YYYYMMDD_HHMMSS}/    # 每次运行的归档
│   ├── input_snapshot.yaml
│   ├── creative_proposals.md / creative_proposals.yaml
│   ├── creative_context.yaml        # （Stage B4 起）
│   ├── assets_context.yaml          # （Stage B6 起）
│   ├── playable_spec_P00X.md
│   ├── playable_config.json         # 机器可读（Stage A 尾巴）
│   ├── asset_plan.yaml              # （Stage B5 起）
│   ├── preview.html                 # 静态预览（--no-preview 可跳过）
│   ├── assets/                      # Stage B 产物
│   │   ├── manifest.json / generation_tasks.json / generation_results.json
│   │   └── <asset files>
│   └── playable.html                # 最终单文件可玩切片（Stage B 产物）
│
├── docs/                         # 文档随 git 入库（真相源）
│   ├── prds/ / specs/ / plans/ / decisions/ / tests/ / backlog/
│
└── tests/
    ├── test_smoke.py
    └── test_*.py                 # 14 个单元 / 集成测试
```

## 关键入口

| 场景 | 命令 |
|------|------|
| 创意 + 设计文档（Stage A） | `python -m src.main <inputs/xxx.yaml> [--proposal P001] [--no-preview]` |
| 从 config 起跑 Stage B（纯渲染） | `python -m src.build <playable_config.json> [--use-fixtures]` |
| 素材编排单步 | `python -m src.assets_build <playable_config.json>` |
| SVG 占位生成 | `python -m src.assets_generate <assets/generation_tasks.json>` |
| **一键 Stage B**（推荐） | `python -m src.playable_build <playable_config.json>` |
| **本地工作台**（推荐） | `python -m src.workbench_server` → 浏览器 http://127.0.0.1:8765 |
| 冒烟测试 | `python -m tests.test_smoke [--last-run]` |
| 全量单测 | `pytest tests/` |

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

**Stage A（`python -m src.main`）**：
1. `input_snapshot.yaml` — 输入快照
2. `creative_proposals.md` / `creative_proposals.yaml` — 3 套创意方案（双格式）
3. `creative_context.yaml` — 人工方向 + 案例 + assets 融合上下文（Stage B4）
4. `assets_context.yaml` — 用户 assets_library 摘要（Stage B6，若 brief 指定）
5. `playable_spec_P00X.md` — 选定方案的详细设计文档
6. `playable_config.json` — 机器可读（template_id / params / slots / asset_plan / size_budget）
7. `asset_plan.yaml` — 素材编排契约（Stage B5）
8. `preview.html` — 静态预览（可选，`--no-preview` 跳过）

**Stage B（`python -m src.playable_build`）** 在同一时间戳目录下追加：
9. `assets/manifest.json` — 素材状态清单
10. `assets/generation_tasks.json` — 待生成任务
11. `assets/generation_results.json` — 占位生成结果
12. `assets/<files>` — reuse / preset / 生成的 SVG
13. `playable.html` — 最终单文件可玩切片（data URI 内嵌素材）

## 给 Claude Code 的协作指南

- 当我让你"实现某个 Agent"时，请先读取对应的 `prompts/` 文件，理解 Agent 的输入输出契约
- 当我让你"修改 prompt"时，请只改 `prompts/` 下的文件，不要碰代码
- 当我说"跑一下测试"时，请先确认虚拟环境已激活，然后运行对应模块的 `__main__` 测试块
- 当代码报错时，请先用清晰的中文向我解释错误原因，再提出修复方案
- 当你发现项目结构和这个文件描述的不一致时，请先告诉我，不要自己改

## 当前进度

> 每个任务的完整背景/决策/回归用例都在 `docs/plans/` 和 `docs/decisions/` 里。下面只保留一句定位。

### Stage A（创意 + 设计文档，已完成）
- [x] 任务 0-9：环境搭建、LLM 客户端（MiniMax-M2.7-highspeed + `<think>` 剥离）、案例库、三个 Agent、主入口、冒烟
- [x] 任务 10：Stage A 尾巴清理，对齐 PRD v1.0，新增 `playable_config.json` 机器可读产出（2026-04-20）
- [x] 任务 11：PRD 升级 v1.1，归档三份架构决策（3D 资产 / 代码生成管线 / 多 Provider），新增 `TPL_QUIZ_HTML` 模板矩阵（2026-04-20）

### Stage B（可玩切片代码生成，已完成 B1-B13）
- [x] B1 `llm_providers` 抽象层：provider 注册表 + agent 绑定 + 预算闸门（MiniMax 落地，Kimi/Claude 架构开放）
- [x] B2 TPL_QUIZ_HTML 模板 + `src/builders/` 管线（picker → slot_filler → param_injector → html_packer）+ `src.build` CLI
- [x] B3 TPL_DRAG 模板 + slot_filler 按 template_id 路由
- [x] B4 creative_context 融合层：人工方向 + 案例 + web_findings 占位
- [x] B5 asset_plan 契约：spec_agent 产出归一化 + 兜底推导
- [x] B6 assets_library 接入：用户上传素材摘要注入 spec_agent prompt
- [x] B7 `src.assets_build` CLI：asset_plan → assets/manifest.json（reuse 真实复制）
- [x] B8 presets/ 预设接入：audio/fonts/images 最小样例，pipeline 支持 `source=preset` 复制
- [x] B9 generation_tasks.json 导出：pending 生成任务结构化 + 样式提示吸收
- [x] B10 `src.assets_generate` CLI：SVG 占位兜底 2D，回写 manifest
- [x] B11 `asset_injector`：assets/manifest.json 以 data URI 注入模板（TPL_QUIZ / TPL_DRAG 都消费）
- [x] B12 `src.playable_build`：一键串联 assets + generate + build
- [x] B13 本地工作台 `src.workbench_server`：标准库 HTTP 服务，浏览器端驱动 Stage A/B，iframe 预览

### Stage B14+（未启动）
- [ ] QA/Fixer L3（Claude Agent SDK 多轮修复，PRD v1.1 §7 预留）
- [ ] 其他 4 个模板（TPL_TAP / TPL_SWIPE / TPL_DRAW / TPL_CHOICE）
- [ ] AI 生成 2D 正式接入（当前仅 SVG 占位）
- [ ] Claude / Kimi provider adapter 文件落地
- [x] 任务 12：Stage B1 · LLM Provider 抽象层（2026-04-21，方案 B：仅落地 MiniMax）
  - 方案 + 计划：`docs/specs/2026-04-20-stage-b1-llm-provider-abstraction.md` / `docs/plans/2026-04-20-stage-b1-llm-provider-plan.md`
  - 新增 `config/llm_providers.yaml`：4 家 provider 声明 + 5 个 agent 绑定 + 预算闸门
  - 新增 `src/llm_providers/` 模块：`base.py`（ABC + UsageStats）、`registry.py`（get_provider + 全局 override + 实例缓存）、`minimax.py`（迁移 `<think>` 剥离 + 重试 + usage 累计）
  - `src/llm_client.py` 改造为向后兼容 shim，阶段 A 三个 agent 零改动仍能跑
  - CLI 新增 `--provider` / `--code-provider`，运行结束打印 LLM 用量 + 超预算 warn
  - 冒烟测试扩充（32 项全绿）+ 回归用例：`docs/tests/stage-b1-llm-provider.md`
  - 端到端跑通：`python -m src.main inputs/example_slg.yaml --proposal P001 --no-preview`，~$0.02/run
  - Kimi/Doubao/Claude adapter 推迟（方案 B）——架构已开放，需要时挂文件即可
<!-- 以下历史任务日志保留，供回溯查阅；新任务请在上方 Stage A/B 清单补一行 -->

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
- [x] 任务 14：测评类模板路由修正 + 创意输出兜底（2026-04-22）
  - 决策归档：`docs/decisions/2026-04-22-quiz-template-routing-fix.md`
  - `prompts/creative_director.md` 新增第 11 条“测评互动类特判”：
    - 命理 / MBTI / 星座 / 塔罗 / 恋爱人格类 brief，3 套方案里至少 1 套必须是“多题选择 → 人格/命格结果”形态
    - 显式列反例：擦除揭秘 / 翻牌抽签 / 拖八卦盘都不算测评互动
  - `prompts/spec_writer.md` 增加 `template_id` 的优先级 0 特判：
    - 测评类 brief + 多题选择玩法 → 强制 `TPL_QUIZ_HTML`
    - 补充“命理翻牌 ≠ TPL_TAP”的错判警告
    - `TPL_QUIZ_HTML` 的 `size_budget` 例外上限为 1024 KB
  - `src/creative_agent.py` 新增产出后校验 + 自动重试：
    - 结构校验（proposal 数量 / 字段 / case_id / 题材分布）
    - 测评类形态校验（至少 1 套真测评互动）
    - 校验失败时把问题回灌给模型整轮重写，最多重试 3 次
  - 新增不联网回归：`tests/test_creative_agent_validation.py`
  - 验证结果：
    - Stage A：同一个 `inputs/example_quiz.yaml` 重新跑通，`playable_config.json` 自动命中 `template_id = TPL_QUIZ_HTML`
    - Stage B：`python -m src.build .../playable_config.json` 产出 `playable.html`，约 14.8 KB，6 题 6 结果，东方命格主题
    - 总成本约 ~$0.023/run
- [x] 任务 15：Stage B3 · TPL_DRAG 模板 + 多模板 slot_filler（2026-04-22）
  - 方案 + 计划：`docs/specs/2026-04-22-stage-b3-tpl-drag.md` / `docs/plans/2026-04-22-stage-b3-tpl-drag-plan.md`
  - 新增模板骨架 `templates/TPL_DRAG/`：`manifest.yaml`（固定 3 组拖拽匹配 schema）+ `skeleton/index.html.j2`（pointer 事件拖拽，单文件 HTML）+ `fixtures/sample_slots.json`
  - 新增 Prompt：`prompts/slot_filler_drag.md`（拖拽归位类 slots JSON 填槽）
  - `src/builders/slot_filler.py` 从单模板 quiz 实现改为按 `template_id` 路由 prompt + 校验器：
    - `TPL_QUIZ_HTML` → `_validate_quiz_slots`
    - `TPL_DRAG` → `_validate_drag_slots`
  - 新增回归：`tests/test_drag_template_pipeline.py`（fixtures 构建闭环）
  - 冒烟扩充：`tests/test_smoke.py` 新增 `TPL_DRAG` 三文件和 `prompts/slot_filler_drag.md`，总计 41 项全绿
  - 文档补齐：`docs/tests/stage-b3-tpl-drag.md`
  - fixtures CLI 验证：`python -m src.build /tmp/tpl_drag_cli/playable_config.json --use-fixtures --output /tmp/tpl_drag_cli`
    - 产物 `playable.html` ≈ 13.96 KB
    - 模板：`TPL_DRAG`
    - 单文件可完成“开场 → 拖拽归位 → 成功页 → CTA”
- [x] 任务 16：Stage B4 · 创意输入层升级 Phase 1（人工方向 + creative_context，2026-04-22）
  - 方案 + 计划：`docs/specs/2026-04-22-stage-b4-creative-context-fusion.md` / `docs/plans/2026-04-22-stage-b4-creative-context-fusion-plan.md`
  - 新增 `src/creative_context_builder.py`：
    - 汇总 `product_brief` / 本地案例库 / 人工方向
    - 产出统一 `creative_context` 结构
    - 当前 `web_findings` 仅保留字段，未启用联网实现
  - `src/main.py` 新增：
    - `--creative-direction`
    - `--creative-direction-file`
    - 每次运行在 `outputs/<ts>/` 下落盘 `creative_context.yaml`
  - `src/creative_agent.py` 支持新输入：
    - 传入 `creative_context` 时，按 `human_direction > web_findings > local_cases` 组装 user message
    - 不传时维持旧逻辑，兼容老调用
  - 新增回归：
    - `tests/test_creative_context_builder.py`
    - `tests/test_creative_agent_context_message.py`
    - `docs/tests/stage-b4-creative-context-fusion.md`
  - 冒烟扩充：新增 `src/creative_context_builder.py` 等检查项，43 项全绿
- [x] 任务 17：Stage B5 · 素材规划契约（asset_plan，2026-04-22）
  - 方案 + 计划：`docs/specs/2026-04-22-stage-b5-asset-plan-contract.md` / `docs/plans/2026-04-22-stage-b5-asset-plan-contract-plan.md`
  - 新增 `src/asset_plan_builder.py`：
    - 若 `spec_writer` 已显式产出 `asset_plan`，则做结构归一化
    - 若模型未产出，则从旧 `slots` 自动推导一份 `inferred_from_slots` 兜底版
  - `src/spec_agent.py` 现在会在落盘前统一补齐 `asset_plan`，并额外输出 `asset_plan.yaml`
  - `prompts/spec_writer.md` 的结构化 JSON 合同已扩充 `asset_plan`
  - 新增回归：
    - `tests/test_asset_plan_builder.py`
    - `docs/tests/stage-b5-asset-plan-contract.md`
  - 冒烟扩充：`playable_config.json` 深度校验新增 `asset_plan` 字段，运行产出允许附带 `asset_plan.yaml`
- [x] 任务 18：Stage B6 · assets_library 最小接入（2026-04-22）
  - 方案 + 计划：`docs/specs/2026-04-22-stage-b6-assets-library-integration.md` / `docs/plans/2026-04-22-stage-b6-assets-library-integration-plan.md`
  - 新增 `src/assets_library.py`：
    - 支持 `product_brief.assets_library` 的相对路径/绝对路径解析
    - 读取 `manifest.yaml` 并摘要成适合注入 LLM 的 `assets_context`
  - `src/main.py` 现在会：
    - 自动加载 assets_library
    - 在 `outputs/<ts>/` 下落盘 `assets_context.yaml`
    - 把 `assets_context` 继续传给 `creative_context_builder` 和 `spec_agent`
  - `src/creative_context_builder.py` 新增 `assets_library` 节点：
    - 进入 `fusion_policy.priority_order`
    - 当前优先级：`human_direction > assets_library > web_findings > local_cases`
  - `src/spec_agent.py` 的 user message 支持注入 `assets_context`
    - 若有合适现成资产，prompt 会引导优先写 `source=reuse` + `asset_ref`
  - 新增样例：
    - `assets_library/example_quiz/manifest.yaml`
    - `inputs/example_quiz_assets.yaml`
  - 新增回归：
    - `tests/test_assets_library.py`
    - `tests/test_spec_agent_asset_context.py`
    - `docs/tests/stage-b6-assets-library-integration.md`
  - 冒烟扩充：总计 50 项全绿
- [x] 任务 19：Stage B7 · 素材阶段 CLI（2026-04-22）
  - 方案 + 计划：`docs/specs/2026-04-22-stage-b7-assets-cli.md` / `docs/plans/2026-04-22-stage-b7-assets-cli-plan.md`
  - 新增 `src/assets_pipeline.py`：
    - 从 `playable_config.json.asset_plan` 生成 `assets/manifest.json`
    - `source=reuse` 时校验 `asset_ref`，若真实文件存在则复制到 `assets/`
    - `generate_2d / generate_3d / preset` 暂记为 `pending_*` 状态
  - 新增 CLI：`python -m src.assets_build <playable_config.json>`
    - 默认自动发现同目录 `assets_context.yaml`
    - 默认输出到同目录 `assets/`
  - 新增回归：
    - `tests/test_assets_pipeline.py`
    - `docs/tests/stage-b7-assets-cli.md`
  - 冒烟扩充：新增 `src/assets_pipeline.py` / `src/assets_build.py` / `tests/test_assets_pipeline.py`
- [x] 任务 20：Stage B8 · preset 素材库接入（2026-04-22）
  - 方案 + 计划：`docs/specs/2026-04-22-stage-b8-presets-library.md` / `docs/plans/2026-04-22-stage-b8-presets-library-plan.md`
  - 新增 `src/presets_library.py`：
    - 默认读取仓库内 `presets/manifest.yaml`
    - 建立按 preset ID 查表索引
  - 新增本地样例 preset 素材库：
    - `presets/manifest.yaml`
    - `presets/audio/` / `presets/fonts/` / `presets/images/` 下的最小样例文件
  - `src/assets_pipeline.py` 现在支持：
    - `source=preset` + `asset_ref` 命中时复制真实文件
    - 状态细分为 `resolved_preset` / `missing_preset_ref` / `missing_preset_file` / `pending_preset`
  - `src/assets_build.py` 新增 `--presets-manifest` 覆盖参数
  - 验证结果：
    - `tests/test_assets_pipeline.py` 覆盖 preset 复制路径
    - `python -m src.assets_build ...` 的手工样例验证已跑通，状态为 `resolved_preset`
  - 冒烟扩充：总计 59 项全绿
- [x] 任务 21：Stage B9 · 生成任务清单导出（2026-04-22）
  - 方案 + 计划：`docs/specs/2026-04-22-stage-b9-generation-task-queue.md` / `docs/plans/2026-04-22-stage-b9-generation-task-queue-plan.md`
  - `src/assets_pipeline.py` 现在会额外输出 `assets/generation_tasks.json`
    - 把 `pending_generate_2d / pending_generate_3d` 转成结构化任务
    - 自动吸收 `assets_context.style_hint`
    - 自动吸收 `input_snapshot.yaml` 中的 `brand_colors / size_tier / style_preference`
  - `src/assets_build.py` 新增：
    - `--input-snapshot`
    - CLI 汇总会打印“待生成任务”数量
  - 新增回归：
    - `tests/test_assets_generation_queue.py`
    - `docs/tests/stage-b9-generation-task-queue.md`
  - 稳定性补充：
    - `assets_context.yaml` 即使只有摘要、没有真实 manifest 文件，也会优雅降级为空索引，不再让素材 CLI 直接失败
  - 冒烟扩充：新增生成任务测试，整体继续全绿（60 项）
- [x] 任务 22：Stage B10 · 最小 2D 占位生成器（2026-04-23）
  - 方案 + 计划：`docs/specs/2026-04-22-stage-b10-placeholder-2d-generator.md` / `docs/plans/2026-04-22-stage-b10-placeholder-2d-generator-plan.md`
  - 新增 `src/assets_generator.py`：
    - 读取 `assets/generation_tasks.json`
    - 对 `generate_2d` 任务生成 SVG 占位图
    - 对 `generate_3d` 任务标记跳过
    - 回写 `assets/manifest.json` 的 `status / output_file / actual_size_kb`
    - 输出 `assets/generation_results.json`
  - 新增 CLI：`python -m src.assets_generate <assets/generation_tasks.json>`
  - 新增回归：
    - `tests/test_assets_generator.py`
    - `docs/tests/stage-b10-placeholder-2d-generator.md`
  - 素材阶段现在可形成闭环：`asset_plan -> assets_build -> generation_tasks.json -> assets_generate -> SVG + manifest 回写`
- [x] 任务 23：Stage B11 · assets manifest 接入代码生成（2026-04-23）
  - 方案 + 计划：`docs/specs/2026-04-23-stage-b11-assets-manifest-in-build.md` / `docs/plans/2026-04-23-stage-b11-assets-manifest-in-build-plan.md`
  - 新增 `src/builders/asset_injector.py`：
    - 读取 `assets/manifest.json`
    - 只内嵌 `resolved_reuse / resolved_preset / generated_placeholder_2d` 且文件存在的素材
    - 输出模板可用的 `assets.by_id / assets.by_role / assets.summary`
  - `src.build` / `build_playable()` 新增素材 manifest 接入：
    - 默认自动发现 `playable_config.json` 同目录下的 `assets/manifest.json`
    - 支持显式 `--assets-manifest`
    - 继续保持单文件 `playable.html`，素材以 data URI 内嵌
  - `TPL_QUIZ_HTML` 已能消费 `background_main / question_card / result_card`
  - `TPL_DRAG` 已能按 `asset_id` 给拖拽卡片和目标区挂图片素材
  - 新增回归：
    - `tests/test_asset_injector.py`
    - `tests/test_build_assets_integration.py`
  - 端到端验证：`assets_build -> assets_generate -> src.build --use-fixtures` 跑通，最终 HTML 确认包含 `data:image/svg+xml;base64,`
- [x] 任务 24：Stage B12 · 一键串联 playable 构建 CLI（2026-04-23）
  - 方案 + 计划：`docs/specs/2026-04-23-stage-b12-one-command-playable-build.md` / `docs/plans/2026-04-23-stage-b12-one-command-playable-build-plan.md`
  - 新增 `src/playable_pipeline.py`：
    - 串联 `prepare_assets()` → `generate_placeholder_assets()` → `build_playable()`
    - 输出最终 `assets/manifest.json` / `assets/generation_results.json` / `playable.html`
    - build 阶段显式使用同一轮刚生成的 `assets/manifest.json`
  - 新增 CLI：`python -m src.playable_build <playable_config.json>`
    - 支持 `--use-fixtures`
    - 支持 `--output / --creative / --assets-context / --presets-manifest / --input-snapshot / --code-provider`
    - CLI 汇总展示生成后的最终素材状态
  - 新增回归：
    - `tests/test_playable_pipeline.py`
    - `docs/tests/stage-b12-one-command-playable-build.md`
  - 手工 CLI 验证通过：最终 HTML 包含 `data:image/svg+xml;base64,`，素材状态显示 `generated_placeholder_2d`
- [x] 任务 25：Stage B13 · 本地最小工作台（2026-04-23）
  - 方案 + 计划：`docs/specs/2026-04-23-stage-b13-local-workbench.md` / `docs/plans/2026-04-23-stage-b13-local-workbench-plan.md`
  - 新增 `src/workbench_server.py`：
    - 标准库 `ThreadingHTTPServer`，不新增 Web 框架依赖
    - `GET /` 返回本地工作台页面
    - `GET /api/state` 扫描 `inputs/*.yaml` 和 `outputs/**/playable_config.json`
    - `POST /api/run-full` 串联 Stage A + `build_full_playable()`
    - `POST /api/build-existing` 从已有 `playable_config.json` 重建 playable
    - `GET /view?path=...` 用 iframe 预览 `playable.html`
  - 安全边界：
    - 服务默认只监听 `127.0.0.1`
    - 前端文件查看仅允许 `outputs/`、`inputs/`、`docs/`，避免读取 `.env`
  - 新增回归：
    - `tests/test_workbench_server.py`
    - `docs/tests/stage-b13-local-workbench.md`
  - HTTP 验证通过：`/` 返回 HTML，`/api/state` 正常返回 inputs 和历史 config

## 已知遗留问题

- **创意 Agent "反锚定"稳定性**：产品画像为 SLG 战争策略时，有概率生成末日/废墟题材。当前已在 `src/creative_agent.py` 增加基础的输出后校验 + 自动重试，能拦住明显回滑，但仍是关键词级规则，未来如果模板继续扩充，建议把“特判规则”从大 prompt 里拆到可组合策略层
- **spec Agent 偶尔残留"加料纠偏"段落**：已加后处理清理（`_postprocess_size_budget`），未来出现新残留模式时可在此函数补正则
