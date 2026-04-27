# Stage B1 · LLM Provider 抽象层 · 回归测试用例

关联方案：`docs/specs/2026-04-20-stage-b1-llm-provider-abstraction.md`

本文档记录 Stage B1 引入的 Provider 抽象层相关回归用例。每次改动 `src/llm_providers/` 或 `src/llm_client.py` 或 `config/llm_providers.yaml` 后，应依次跑通本文档的所有用例。

---

## 用例 1：注册表自检（不联网）

### 1.1 配置可加载、绑定正确

- **前置条件**：无
- **执行命令**：
  ```bash
  python -m src.llm_providers.registry
  ```
- **预期结果**：
  - 打印配置文件路径、4 个 provider 名、5 个 agent 绑定
  - 最后一行 `✅ 配置加载正常`

### 1.2 未知 provider 给出友好错误

- **执行命令**：
  ```bash
  python -c "
  from src.llm_providers import get_provider
  try:
      get_provider('creative_agent', override='unknown_xyz')
  except ValueError as e:
      print(f'✅ {e}')"
  ```
- **预期结果**：打印 `❌ provider 'unknown_xyz' 未在 llm_providers.yaml 中声明。可用 provider：['minimax', 'kimi', 'doubao', 'claude']`

### 1.3 未实现 adapter 给出友好错误

- **执行命令**：
  ```bash
  python -c "
  from src.llm_providers.registry import set_global_override, get_provider, reset_instances
  reset_instances()
  set_global_override('kimi')
  try:
      get_provider('creative_agent')
  except NotImplementedError as e:
      print(f'✅ 友好错误：{e}')"
  ```
- **预期结果**：报错信息含 `尚未实现（Stage B1 阶段仅落地 MiniMax）`

---

## 用例 2：向后兼容 shim

### 2.1 `src/llm_client.py` 单测联通性

- **前置条件**：`.env` 含有效 `MINIMAX_API_KEY`
- **执行命令**：
  ```bash
  python -m src.llm_client
  ```
- **预期结果**：
  - 打印 `✅ 测试通过！shim → provider → MiniMax 全链路工作正常`
  - 打印内部日志含 `[MiniMax] LLM 调用成功`

### 2.2 阶段 A 三个 agent 零改动

- **执行命令**：
  ```bash
  python -c "
  from src.creative_agent import generate_proposals
  from src.spec_agent import generate_spec
  from src.preview_agent import generate_preview
  from src.llm_client import call_llm, DEFAULT_MODEL
  print('✅ 阶段 A agents 全部可 import, call_llm 签名保留')"
  ```
- **预期结果**：打印 `✅ 阶段 A agents 全部可 import`

---

## 用例 3：CLI 参数

### 3.1 `--help` 显示 provider 相关参数

- **执行命令**：
  ```bash
  python -m src.main --help | grep -E "provider|code-provider"
  ```
- **预期结果**：看到 `--provider` 和 `--code-provider` 两行描述

### 3.2 非法 provider 早期拦截

- **执行命令**：
  ```bash
  python -m src.main inputs/example_slg.yaml --provider xxx
  ```
- **预期结果**：第一行 stderr/stdout 含 `❌ 未知 provider：xxx`，exit code 非 0（不会走到真实 LLM 调用）

---

## 用例 4：端到端 + 用量汇总

### 4.1 默认路径（MiniMax）跑通

- **前置条件**：`.env` 含 `MINIMAX_API_KEY`
- **执行命令**：
  ```bash
  python -m src.main inputs/example_slg.yaml --proposal P001 --no-preview
  ```
- **预期结果**：
  - 产出目录 `outputs/<ts>/` 包含 `input_snapshot.yaml` / `creative_proposals.md` / `creative_proposals.yaml` / `playable_spec_P001.md` / `playable_config.json`
  - 末尾出现用量汇总块 `💰 LLM 用量汇总（本次运行）`，含 `[minimax]` 调用次数、token 数、`$` 估算成本
  - `playable_config.json` 可 `json.load()` 且含 `template_id` / `params` / `slots` / `size_budget`

### 4.2 冒烟全绿

- **执行命令**：
  ```bash
  python -m tests.test_smoke --last-run
  ```
- **预期结果**：`🎉 冒烟测试全部通过`

### 4.3 请求超时不会无限挂死（2026-04-22 新增）

- **前置条件**：`.env` 含 `MINIMAX_API_KEY`
- **执行命令**：
  ```bash
  python -m src.main inputs/example_quiz.yaml --proposal P001 --no-preview
  ```
- **预期结果**：
  - 如果 MiniMax 长时间不返回，单次请求会在约 45 秒后打印：
    `请求超时（>45 秒未返回）`
  - 会继续进入第 2 / 第 3 次重试，而不是一直卡在第 1 次调用
  - 3 次都超时后，最终抛出 `RuntimeError` 并退出，不会无期限挂死终端
  - 如果服务恢复正常，则任一重试轮次成功后继续走后续流程

---

## 用例 5：Provider 覆盖优先级

> 当 kimi / doubao / claude adapter 实现后补齐本用例。当前 Stage B1 仅 MiniMax，故这些 override 应命中"未实现"报错。

- **执行命令**（kimi adapter 落地后）：
  ```bash
  KIMI_API_KEY=xxx python -m src.main inputs/example_slg.yaml --provider kimi --proposal P001 --no-preview
  ```
- **预期结果**：
  - 日志中出现 `🔧 LLM provider 全局覆盖为：kimi`
  - LLM 调用日志 prefix 变为 `[Kimi]`
  - 用量汇总行显示 `[kimi]` 而不是 `[minimax]`

---

## 已知降级路径

- 用户未设 `MINIMAX_API_KEY`：`MiniMaxProvider._get_client()` 抛 `ValueError`，含提示
- `config/llm_providers.yaml` 缺失：`registry._load_config()` 抛 `FileNotFoundError`
- 未实现的 provider（kimi/doubao/claude，Stage B1 阶段）：`_build_adapter` 抛 `NotImplementedError`，含友好文案
- Provider 调用失败（网络/API）：MiniMax adapter 内置 3 次重试 + 2 秒间隔；单次请求 45 秒超时，最后一次仍失败抛 `RuntimeError`
