# Stage B1 · LLM Provider 抽象层 · 方案设计

- **日期**：2026-04-20
- **关联 PRD**：`docs/prds/2026-04-20-playmaker-v1.1.md`（第 11 章）
- **关联决策**：`docs/decisions/2026-04-20-multi-provider-llm-strategy.md`

## 背景与动机

阶段 A 的 `src/llm_client.py` 硬编码 MiniMax 的 endpoint 和鉴权，`creative_agent` / `spec_agent` / `preview_agent` 都直接 import 它。Stage B 要做代码生成，需要根据任务选不同 provider（创意用 MiniMax 省钱，代码生成可能切 Claude 提升稳定性），现状无法支持。

- **提出方**：Stage B 规划（PRD v1.1 第 11 章）
- **约束**：
  - 默认绑定保持 MiniMax（用户明确要求）
  - 不能破坏阶段 A 已跑通的三条管线
  - 新 provider 接入成本要低（挂一个 adapter 就能跑）

## 现状分析

```
src/llm_client.py  ──(import)──→  creative_agent / spec_agent / preview_agent
       │
       └── 硬编码：openai.OpenAI(base_url=MINIMAX_URL, api_key=MINIMAX_API_KEY)
           硬编码：model="MiniMax-M2.7-highspeed"
           硬编码：<think> 标签剥离（MiniMax 特有）
```

痛点：
1. 换 provider 要改 `llm_client.py` 本体，回不去
2. `<think>` 剥离是 MiniMax 特有行为，塞在通用 client 里污染抽象
3. 没有地方配置"哪个 Agent 用哪个 provider"
4. 没有 tool-use / 多轮对话的接口（Stage B 代码生成需要）

## 调研与备选方案

### 方案 A：在 `llm_client.py` 里加 if-else 分支
- 调研：看 LangChain/LiteLLM 的做法，它们内部也是 adapter 模式
- 验证：直接加 `if provider == 'minimax': ... elif provider == 'claude': ...`
- 结论：代码会快速膨胀，不同 provider 的 response 格式、tool-use schema 都不同，塞一起难维护

### 方案 B：引入 LiteLLM / LangChain 做抽象
- 调研：LiteLLM 声称支持 100+ provider，统一 OpenAI 接口
- 验证：读了 LiteLLM 的 MiniMax 支持，实际是靠 OpenAI 兼容模式走通，但 `<think>` 剥离、中文 provider 的细节不处理；LangChain 引入的依赖和抽象层级过重
- 结论：对 MVP 规模过于重，且我们的 provider 清单有限（4 家），不如自己写薄层

### 方案 C（采用）：自己写薄抽象层，按能力分级
- 定义一个抽象基类 `BaseLLMProvider`，每家一个 adapter 类
- 配置文件 `config/llm_providers.yaml` 声明 provider 属性 + agent 绑定
- 入口 `get_provider(agent_name)` 按配置返回对应 adapter
- 验证：简单写 MiniMax + Claude 两家原型，`creative_agent` 切过去跑，通
- 结论：代码量小（~300 行）、可控、可测

## 决策与取舍

采用**方案 C**：自写薄抽象层。

- **核心理由**：provider 数量有限（≤5 家），我们需要的能力也有限（chat / chat_with_tools），不值得引入 LiteLLM 这种重型依赖
- **取舍**：放弃"开箱即用 100+ provider"的广度，换取代码的可读性和可控性
- **风险**：后续如果要快速新增 provider（比如 Gemini、通义千问），adapter 要自己写——可接受，Stage B 路线内不会超过 5 家

## 技术方案

### 目录结构

```
src/
  llm_providers/
    __init__.py              # 暴露 get_provider()
    base.py                  # BaseLLMProvider 抽象基类
    minimax.py               # MiniMax adapter（含 <think> 剥离）
    kimi.py                  # Kimi (moonshot) adapter
    doubao.py                # Doubao (volcano) adapter
    claude.py                # Claude adapter（走 anthropic SDK 原生）
    registry.py              # 读 yaml + 按 agent_name 返回 provider 实例
  llm_client.py              # 向后兼容 shim：内部转调 get_provider("legacy")
```

### BaseLLMProvider 接口

```python
class BaseLLMProvider(ABC):
    name: str                          # "minimax" / "kimi" / ...
    capabilities: set[str]             # {"L1", "L2"} 等

    @abstractmethod
    def chat(self, messages, *, temperature=0.8, max_tokens=None, **kw) -> str:
        """L1/L2：单轮对话，返回 content 字符串"""

    @abstractmethod
    def chat_with_tools(self, messages, tools, *, temperature=0.2, **kw) -> dict:
        """L2/L3：带 tool-use 的对话，返回 {content, tool_calls}"""

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities
```

### config/llm_providers.yaml 格式

```yaml
providers:
  minimax:
    base_url: https://api.minimax.chat/v1
    api_key_env: MINIMAX_API_KEY
    default_model: MiniMax-M2.7-highspeed
    capabilities: [L1, L2]
    strip_think_tags: true

  kimi:
    base_url: https://api.moonshot.cn/v1
    api_key_env: KIMI_API_KEY
    default_model: moonshot-v1-32k
    capabilities: [L1, L2]

  doubao:
    base_url: https://ark.cn-beijing.volces.com/api/v3
    api_key_env: DOUBAO_API_KEY
    default_model: doubao-1-5-pro-32k
    capabilities: [L1]

  claude:
    native_sdk: anthropic
    api_key_env: ANTHROPIC_API_KEY
    default_model: claude-sonnet-4-5
    capabilities: [L1, L2, L3, L3_native]

agent_bindings:
  creative_agent:  minimax
  spec_agent:      minimax
  preview_agent:   minimax
  code_customizer: minimax    # Stage B2
  qa_fixer:        minimax    # Stage B5

budget:
  per_run_usd: 0.5
  per_month_usd: 500
```

### 解析入口

```python
# src/llm_providers/__init__.py
def get_provider(agent_name: str, override: str | None = None) -> BaseLLMProvider:
    cfg = _load_config()
    name = override or cfg["agent_bindings"][agent_name]
    return _build_adapter(name, cfg["providers"][name])
```

### 向后兼容

- 保留 `src/llm_client.py`，内部改为：
  ```python
  from src.llm_providers import get_provider
  _default = get_provider("creative_agent")  # 或 "legacy"
  def call_llm(prompt, **kw):   # 旧 API
      return _default.chat([{"role": "user", "content": prompt}], **kw)
  ```
- 这样 `creative_agent.py` / `spec_agent.py` / `preview_agent.py` **零改动**也能跑
- 后续逐步改为显式 `get_provider("creative_agent").chat(...)`

### CLI 参数

`src/main.py` 新增：
- `--provider <name>`：全局覆盖所有 L1 agent 的绑定
- `--code-provider <name>`：仅覆盖 code_customizer / qa_fixer（Stage B2+ 生效）

### 预算闸门

- `BaseLLMProvider` 内部累加 token（按 usage 字段）
- 单次 run 结束时打印 cost 预估
- 超 `per_run_usd` 警告（不 block）；超 `per_month_usd` 警告 + 询问

## 里程碑拆分（见 plan）

1. Base + config + registry（2 天）
2. MiniMax adapter + 向后兼容 shim（1 天）
3. Kimi + Doubao adapter（1 天）
4. Claude adapter（anthropic SDK）（1 天）
5. CLI 参数 + 预算统计（1 天）
6. 冒烟测试扩充 + 回归（0.5 天）

## 已知风险

- Kimi/Doubao 的 OpenAI 兼容度细节差异（尤其 stream / tool-use）→ 到时再补 adapter
- Claude SDK 依赖引入会增大 `requirements.txt`，默认不装、可选依赖
- 用户没配某个 provider 的 API key 时要有清晰错误（不是 KeyError 崩）
