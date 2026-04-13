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
- LLM：Anthropic Claude API（claude-sonnet-4-6）
- 配置：YAML（PyYAML）、环境变量（python-dotenv）
- 模板：Jinja2（用于预览页生成）
- 不使用任何 Web 框架、数据库、Agent 框架

## 项目结构

```
playable-ads-agent/
├── .env                         # API key（不提交到 git）
├── .env.example                 # 环境变量模板
├── README.md                    # 项目说明
├── CLAUDE.md                    # Claude Code 全局上下文（本文件）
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
│   ├── llm_client.py            # Claude API 封装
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

- `src/llm_client.py`：Claude API 的封装，所有 Agent 都通过它调用 LLM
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

## 给 Claude Code 的协作指南

- 当我让你"实现某个 Agent"时，请先读取对应的 `prompts/` 文件，理解 Agent 的输入输出契约
- 当我让你"修改 prompt"时，请只改 `prompts/` 下的文件，不要碰代码
- 当我说"跑一下测试"时，请先确认虚拟环境已激活，然后运行对应模块的 `__main__` 测试块
- 当代码报错时，请先用清晰的中文向我解释错误原因，再提出修复方案
- 当你发现项目结构和这个文件描述的不一致时，请先告诉我，不要自己改

## 当前进度

- [x] 任务 0：环境准备
- [x] 任务 1：项目骨架初始化 + CLAUDE.md
- [ ] 任务 2：LLM 客户端封装
- [ ] 任务 3：案例库采集与结构化
- [ ] 任务 4：创意策划 Agent 的 Prompt 设计
- [ ] 任务 5：创意策划 Agent 的代码实现
- [ ] 任务 6：设计文档 Agent
- [ ] 任务 7：预览页 Agent
- [ ] 任务 8：主入口整合
- [ ] 任务 9：端到端测试与迭代
