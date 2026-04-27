# 多 LLM Provider 策略决策记录

- **日期**：2026-04-20
- **关联 PRD**：`docs/prds/2026-04-20-playmaker-v1.1.md`（第 11 章）
- **决策人**：PM + Claude

## 背景

阶段 A 硬编码用 MiniMax（`MINIMAX_API_KEY` + OpenAI 兼容接口）。Stage B 引入代码生成后，对 LLM 的需求分化：
- 创意/设计文档：纯文本，中文味道优先 → MiniMax/Kimi/Doubao 都合适
- 代码生成：工具调用稳定性优先 → Claude 明显更强，但中文厂商也在追赶
- 厂商不希望被单一 API 锁死（成本、合规、可用性）

## 调研的备选方案

### 方案 A：一个厂商用到底（当前状态）
- ✅ 实现最简单
- ❌ 失去议价能力，单点故障风险，不同任务用同一家等于吃短板

### 方案 B：硬编码多家 if-else 分支
- ✅ 直接
- ❌ 代码里满是 `if provider == 'xxx':`，新增 provider 要改一堆文件

### 方案 C（采用）：Provider 抽象层 + 能力分级 + Agent 绑定
- 所有 provider 实现同一套接口（`chat`/`stream`/`tool_use`）
- 按能力分 **L1（文本生成）/ L2（单轮代码生成）/ L3（多轮代码修改）/ L3_native（Claude Agent SDK）**
- 每个 Agent 在 `config/llm_providers.yaml` 里绑定默认 provider，可命令行覆盖
- ✅ 开放架构，新 provider 挂一个实现类就能接入
- ✅ 可按能力选型：创意用便宜的、代码用稳的
- ❌ 抽象层本身有维护成本

## 决策

采用**方案 C（Provider 抽象层 + 能力分级）**。

### 默认绑定（按用户要求，暂时全部默认 MiniMax）

```yaml
agent_bindings:
  creative_agent:   minimax   # L1
  spec_agent:       minimax   # L1
  preview_agent:    minimax   # L1
  code_customizer:  minimax   # L2（Stage B2）
  qa_fixer:         minimax   # L3（Stage B5）
```

命令行覆盖：`python -m src.main --provider kimi` / `--code-provider claude`

### Provider 能力矩阵（实测结论）

| Provider | L1 文本 | L2 单轮代码 | L3 多轮 agentic | 备注 |
|----------|--------|-----------|----------------|------|
| MiniMax (M2.7-highspeed) | ✅ | 🟡 | 🟡 | 当前默认，中文好，代码 tool-use 约 40-50% |
| Kimi (moonshot-v1) | ✅ | 🟡 | 🟡 | 长上下文优势，tool-use 约 40-50% |
| Doubao (doubao-1.5) | ✅ | 🔴 | 🔴 | 文本稳定，代码 tool-use 差 |
| Claude (Sonnet/Opus) | ✅ | ✅ | ✅ | Agent SDK 原生支持，tool-use ≥85%，贵 + 合规需注意 |

**使用建议**：Stage B2 跑通默认流后，若 L2/L3 环节稳定性不达标，优先允许 `--code-provider claude` 逃生。

### 预算闸门

`config/llm_providers.yaml` 定义：
- 单次跑 token 预算 ≤ $0.5
- 单月 token 预算 ≤ $500
- 超限 warn + 询问确认

## 取舍与风险

**放弃**：
- 让 Claude 做默认 provider 的念头（用户明确要求默认 MiniMax，尊重）

**风险**：
- Provider 接口漂移（各家 function calling 格式微妙不同）→ 缓解：抽象层做归一化，每家一个 adapter 单独测
- 默认 MiniMax 在代码环节稳定性不足 → 缓解：Stage B2 验证后若不达标，切默认到 Kimi 或允许 auto-fallback
- Claude API 在国内合规性 → 缓解：Claude 仅作为可选项，用户自行判断；不做默认

## 后续动作

- Stage B1：实现 `src/llm_providers/` 抽象层 + MiniMax/Kimi/Doubao 三家 adapter
- Stage B1：添加 `config/llm_providers.yaml` 与 CLI 参数 `--provider` / `--code-provider`
- Stage B5：接入 Claude Agent SDK adapter（作为 L3_native）
