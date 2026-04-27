# 代码生成架构决策记录

- **日期**：2026-04-20
- **关联 PRD**：`docs/prds/2026-04-20-playmaker-v1.1.md`（第 8 章 · 模块 ④）
- **决策人**：PM + Claude

## 背景

阶段 A 产出的是设计文档（Markdown + JSON config），不产出可跑代码。Stage B 要实现"配置 → 可运行 HTML 切片"的自动化。关键问题：**LLM 在这条管线里扮演什么角色？**

## 调研的备选方案

### 方案 A：纯 LLM 端到端生成整个 HTML
- 让 LLM 一口气产出完整 `index.html` + `game.js`
- ✅ 架构最简单
- ❌ 产出不稳定：每次输出不同、易漏 API、包体难控
- ❌ 无法复用模板资产，每次都重新生成浪费 token
- ❌ 难以回归测试

### 方案 B：集成 Claude Code（交互式 CLI）
- 调用 `claude-code` 命令做代码修改
- ❌ Claude Code 是面向开发者的交互式工具，不适合嵌入生产管线
- ❌ 没有稳定的 API 契约

### 方案 C（采用）：分层流水线 · 确定性脚本为主 + LLM 限定环节
- **6 步管线**：① 选模板 → ② 资产就位 → ③ 参数注入 → ④ 逻辑定制（LLM） → ⑤ 打包 → ⑥ QA 修复（LLM）
- 步骤 ①②③⑤ 用确定性 Python 脚本（无 LLM）
- 步骤 ④⑥ 用 LLM（`L2 单轮代码生成` 或 `L3 多轮 agentic 修改`）
- ✅ 95% 的路径确定、可回归
- ✅ LLM 只在"确需创造"的环节出手，token 成本可控
- ✅ 各步骤可独立测试和替换

## 决策

采用**方案 C（分层流水线）**。

### LLM 调用层级

| 层级 | 用途 | 调用模式 | 应用环节 |
|------|------|----------|---------|
| L1 | 纯文本生成 | 单轮 Chat | 创意/设计文档（Stage A 已用） |
| L2 | 单轮代码生成 | 单轮 Chat + JSON 输出 | 步骤 ④ 逻辑定制 |
| L3 | 多轮 agentic 代码修改 | 多轮 + tool-use | 步骤 ⑥ QA 修复 |

### Claude 使用策略

- **Claude Agent SDK**（headless Python/TS 库）：L3 多轮代码修改用它，原生支持工具调用 + 文件编辑
- **不**用 Claude Code CLI：它是交互式终端工具，不嵌入生产管线
- **不**必须用 Claude：通过 Provider 抽象层，用户可选 MiniMax/Kimi/Doubao/Claude（见多 Provider 决策文档）

### 模板矩阵

- 2D：TPL_TAP / TPL_DRAG / TPL_SWIPE / TPL_DRAW / TPL_CHOICE（Phaser 3）
- 3D：TPL_3D_RUNNER / TPL_3D_BATTLE / TPL_3D_PHYSICS（PlayCanvas Engine，Stage B4）

每个模板有固定骨架 + 可参数化的槽位（slots），LLM 只在 slots 内生成局部代码，不碰骨架。

## 取舍与风险

**放弃**：
- "让 LLM 写整个切片"的幻想（不稳定、不可回归、贵）
- 集成 Claude Code CLI 的想法（工具定位错配）

**风险**：
- L3 多轮 agentic 修改的 token 成本不可预测 → 缓解：在 `config/llm_providers.yaml` 设预算闸门（单次跑 ≤$0.5、单月 ≤$500）
- 模板骨架的 API 演进会破坏 LLM 生成的 slot 代码 → 缓解：slot 契约版本化，模板升级时跑 golden-test
- L2 单轮代码生成在 MiniMax/Kimi 上的稳定性低于 Claude → 缓解：允许按 agent 切换 provider（`--code-provider claude`）

## 后续动作

- Stage B2：做步骤 ①②③⑤ 的确定性脚本 + 第一个 2D 模板
- Stage B2：跑通步骤 ④ 的 L2 调用（默认 MiniMax，可切 Claude）
- Stage B5：接入 Claude Agent SDK 做步骤 ⑥ 的 L3 QA 修复
