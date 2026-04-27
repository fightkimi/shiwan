# Stage B1 · LLM Provider 抽象层 · 执行计划

## 关联
- 方案：`docs/specs/2026-04-20-stage-b1-llm-provider-abstraction.md`
- PRD：`docs/prds/2026-04-20-playmaker-v1.1.md`（第 11 章）
- 决策：`docs/decisions/2026-04-20-multi-provider-llm-strategy.md`

## 子任务

- [x] 1. 抽象基类 + 配置加载
  - 做什么：`src/llm_providers/base.py` 定义 `BaseLLMProvider`（chat / chat_with_tools / supports）；`registry.py` 实现 `_load_config()` + `_build_adapter()` + `get_provider(agent_name, override=None)`
  - 涉及：`src/llm_providers/__init__.py`、`base.py`、`registry.py`（新建）、`config/llm_providers.yaml`（新建）
  - 验收：`get_provider("creative_agent")` 返回正确类型的对象，不联网的单测通过

- [x] 2. MiniMax adapter + 向后兼容 shim
  - 做什么：`src/llm_providers/minimax.py` 实现 `MiniMaxProvider`，包含 `<think>` 剥离 + 空内容兜底（从旧 `llm_client.py` 迁移）；改造 `src/llm_client.py` 为 shim，内部转调 `get_provider`
  - 涉及：`src/llm_providers/minimax.py`（新建）、`src/llm_client.py`（改造）
  - 验收：`creative_agent` / `spec_agent` / `preview_agent` 代码零改动，跑 `python -m src.main inputs/example_slg.yaml --no-preview` 能完整跑通

- [ ] 3. Kimi + Doubao adapter（**推迟**，Stage B1 方案 B：仅落地 MiniMax，其他 adapter 按需补）
  - 做什么：两家都是 OpenAI 兼容接口，继承一个 `OpenAICompatibleProvider` 中间基类减重复
  - 涉及：`src/llm_providers/openai_compatible.py`（新建基类）、`kimi.py`、`doubao.py`
  - 验收：`get_provider("creative_agent", override="kimi")` 能跑出方案（需要用户配 `KIMI_API_KEY`，没配时给出友好错误）

- [ ] 4. Claude adapter（anthropic SDK）（**推迟**，同上）
  - 做什么：`claude.py` 用 `anthropic` Python SDK（不走 OpenAI 兼容）；`requirements.txt` 加入 `anthropic` 作为**可选依赖**（extras_require 或 try-import）
  - 涉及：`src/llm_providers/claude.py`（新建）、`requirements.txt`、`.env.example`（加 `ANTHROPIC_API_KEY`）
  - 验收：`get_provider("creative_agent", override="claude")` 在配了 key 的环境下能跑通；未装 anthropic 包时给出 `pip install anthropic` 的清晰提示

- [x] 5. CLI 参数 + 预算统计
  - 做什么：`src/main.py` 加 `--provider` / `--code-provider` 参数；`BaseLLMProvider` 累加 token usage；`run_pipeline` 结束时打印本次 cost 预估；读 `budget.per_run_usd` 做警告
  - 涉及：`src/main.py`、`src/llm_providers/base.py`（加 usage 累加）、`config/llm_providers.yaml`（价格表）
  - 验收：`python -m src.main inputs/example_slg.yaml --provider kimi --no-preview` 跑通；末尾打印"本次消耗 ~$0.xx"

- [x] 6. 冒烟测试扩充 + 回归用例文档
  - 做什么：`tests/test_smoke.py` 加"provider 可加载"检查（不联网）；新增 `docs/tests/stage-b1-llm-provider.md` 记录回归用例（切 provider 跑管道的命令）
  - 涉及：`tests/test_smoke.py`、`docs/tests/stage-b1-llm-provider.md`（新建）
  - 验收：`python -m tests.test_smoke` 通过；回归文档含可执行命令

- [x] 7. 端到端验证 + CLAUDE.md 更新
  - 做什么：默认（minimax）跑通 + `--provider kimi` 跑通（若用户配了 key）；把任务 12 写入 CLAUDE.md 进度
  - 涉及：`CLAUDE.md`
  - 验收：两条路径都有产出目录，`playable_config.json` 合法
