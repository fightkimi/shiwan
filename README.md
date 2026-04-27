# PlayMaker — 试玩广告创意生成 Agent

**Stage B13（2026-04-23）** · 从产品画像到可玩试玩广告 HTML 的本地 Python CLI 工具。

一键把"策略游戏 / 命理测评 / 养成休闲"这类产品画像，经 LLM Agent 写出 3 套创意方案 + 技术规格 + 素材编排 + 单文件可玩 `playable.html`。**MVP 阶段**，不接投放平台、不面向最终用户，当前定位是给 PM / 创意策划 / 开发者自用的本地工具。

---

## 能做什么

```
产品画像(yaml)
    │
    ▼
┌───────────── Stage A （创意 + 设计文档） ──────────────┐
│  创意 Agent   → creative_proposals.md / .yaml （3 套方案）│
│  设计文档 Agent → playable_spec_P00X.md                  │
│                 playable_config.json （机器可读）        │
│                 asset_plan.yaml                         │
│  预览 Agent   → preview.html                            │
└─────────────────────────────────────────────────────────┘
    │
    ▼
┌───────────── Stage B （素材编排 + 代码生成） ───────────┐
│  asset_plan      → assets/manifest.json                 │
│                    （reuse / preset / pending_generate）│
│  assets_generate → SVG 占位图兜底                       │
│  slot_filler     → LLM L2 填槽（quiz / drag）            │
│  param_injector  → Jinja2 渲染模板                      │
│  asset_injector  → 素材 data URI 内嵌                   │
│                                                         │
│  →  playable.html （单文件，可直接浏览器打开）           │
└─────────────────────────────────────────────────────────┘
```

**已落地玩法模板**：`TPL_QUIZ_HTML`（测评类，6 题 → 人格结果）· `TPL_DRAG`（拖拽归位）
**默认 LLM**：MiniMax-M2.7-highspeed（OpenAI 兼容协议，`openai` SDK 调用）
**预算**：~$0.02-$0.03 / Stage A 单次运行；~$0.002 / Stage B 填槽单次

---

## 快速开始

### 1. 环境准备

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 填入 MINIMAX_API_KEY（必填）
```

### 2. 本地工作台（推荐，图形化）

```bash
python -m src.workbench_server
# 浏览器访问 http://127.0.0.1:8765
```

工作台提供两个按钮：
- **生成试玩广告** — 选一个 `inputs/*.yaml` + 可选"人工创意方向" → 一键跑完 Stage A + Stage B
- **打开并重建** — 从历史 `outputs/**/playable_config.json` 直接重建 `playable.html`（跳过 LLM 创意阶段，省钱）

生成完成后右侧 iframe 直接预览可玩页面，LLM 累计花费实时显示。

### 3. CLI 方式

| 场景 | 命令 |
|------|------|
| Stage A（创意 + 设计文档） | `python -m src.main inputs/example_slg.yaml --proposal P001` |
| 从已有 config 一键跑 Stage B | `python -m src.playable_build outputs/<ts>/playable_config.json` |
| 只跑素材编排 | `python -m src.assets_build outputs/<ts>/playable_config.json` |
| 只跑 SVG 占位生成 | `python -m src.assets_generate outputs/<ts>/assets/generation_tasks.json` |
| 只跑模板渲染（纯填槽） | `python -m src.build outputs/<ts>/playable_config.json [--use-fixtures]` |
| 冒烟测试 | `python -m tests.test_smoke` |
| 全量单测 | `pytest tests/` |

`--use-fixtures` 让 Stage B 跳过 LLM 填槽直接用模板内置 sample JSON，**完全离线、零成本**，适合测流水线是否能正常跑。

---

## 输出产物

每次运行在 `outputs/YYYYMMDD_HHMMSS/` 下归档：

```
outputs/20260424_103000/
├── input_snapshot.yaml               # 输入快照
├── creative_proposals.md / .yaml     # 3 套创意方案（双格式）
├── creative_context.yaml             # 人工方向 + 案例融合
├── assets_context.yaml               # 可复用素材摘要（若 brief 指定）
├── playable_spec_P001.md             # 详细设计文档
├── playable_config.json              # 机器可读配置
├── asset_plan.yaml                   # 素材编排契约
├── preview.html                      # 静态预览
├── assets/
│   ├── manifest.json                 # 素材状态清单
│   ├── generation_tasks.json         # 待生成任务
│   ├── generation_results.json       # 占位生成结果
│   └── <asset files>                 # SVG / 复用 / preset
└── playable.html                     # 最终单文件可玩切片
```

---

## 项目文档

真相源全部在 `docs/` 下，随 git 入库：

- **PRD**：`docs/prds/2026-04-20-playmaker-v1.1.md`（当前真相源）
- **架构决策**：`docs/decisions/`（3D 资产策略 / 代码生成管线 / 多 Provider / CLI vs 工作台定位…）
- **每阶段方案 / 计划 / 回归用例**：`docs/specs/` · `docs/plans/` · `docs/tests/`
- **Claude Code 协作指南**：`CLAUDE.md`（项目结构 · 代码风格 · 所有任务进度）

---

## 技术栈

- Python 3.9+
- LLM：MiniMax（默认）/ Doubao（已落地 adapter）· 架构预留 Kimi / Claude
- 模板：Jinja2（StrictUndefined）
- HTTP 服务：标准库 `http.server`（工作台专用，不引入 Web 框架）
- 测试：pytest + 冒烟测试脚本
- **不使用**：任何 Web 框架、数据库、Agent 框架（LangChain / CrewAI 等）、前端构建工具

---

## 定位与边界

✅ **做**：Stage A 创意产出 · Stage B 单文件 `playable.html` 生成 · 本地工作台调试界面 · SVG 占位素材兜底
❌ **不做**：生产级美术素材生成 · 3D 资产生成（PRD v1.1 决策走"用户上传"） · 面向最终用户的 SaaS 产品 · 投放平台对接 · QA/Fixer L3（Stage B14+ 预留）

更完整的边界讨论见 `docs/decisions/2026-04-23-cli-vs-workbench-scope.md`。
