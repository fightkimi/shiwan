# 阶段 A 尾巴清理 · 回归测试用例

关联方案：`docs/specs/2026-04-20-stage-a-tail-cleanup.md`

本文档记录 2026-04-20 补齐的两处功能（Schema 兼容层、`playable_config.json` 产出）的回归测试用例。每次改动相关代码后，应依次跑通本文档的所有用例。

---

## 用例 1：产品画像 Schema 兼容层

### 1.1 新 schema（PRD 5.3 字段）正常归一化

- **前置条件**：venv 已激活
- **执行命令**：
  ```bash
  python -c "from src.utils import load_yaml, normalize_product_brief; \
             b = normalize_product_brief(load_yaml('inputs/example_slg.yaml')); \
             assert b['size_tier'] == 'premium_8mb'; \
             assert 'emotion_tone' in b and 'style_preference' in b; \
             assert 'package_size_limit_mb' not in b; \
             print('✅ 新 schema OK')"
  ```
- **预期结果**：打印 `✅ 新 schema OK`，无 AssertionError

### 1.2 legacy schema（旧字段）自动映射

- **前置条件**：`inputs/example_slg_legacy.yaml` 存在
- **执行命令**：
  ```bash
  python -c "from src.utils import load_yaml, normalize_product_brief; \
             b = normalize_product_brief(load_yaml('inputs/example_slg_legacy.yaml')); \
             assert b['size_tier'] == 'premium_8mb'; \
             assert b['emotion_tone'] == ['策略感', '掌控欲', '逆转爽感', '指挥大军的权力感']; \
             assert 'emotion_selling_points' not in b; \
             assert 'forbidden_elements' not in b; \
             print('✅ legacy schema OK')"
  ```
- **预期结果**：打印 `✅ legacy schema OK`

---

## 用例 2：`_split_spec_and_config` 切分函数

### 2.1 四种情况的单元测试

- **执行命令**：
  ```bash
  python -c "
  from src.spec_agent import _split_spec_and_config
  # Case 1: 正常合法 JSON
  r = '''# spec\n---CONFIG-JSON---\n\n\`\`\`json\n{\"template_id\": \"TPL_TAP\"}\n\`\`\`\n'''
  md, cfg, info = _split_spec_and_config(r)
  assert info['parse_ok'] and cfg['template_id'] == 'TPL_TAP'
  # Case 2: 无分隔符
  md, cfg, info = _split_spec_and_config('# spec\n纯 markdown')
  assert cfg is None and not info['has_separator']
  # Case 3: JSON 坏
  r3 = '# spec\n---CONFIG-JSON---\n\n\`\`\`json\n{bad}\n\`\`\`'
  md, cfg, info = _split_spec_and_config(r3)
  assert cfg is None and info['has_separator'] and not info['parse_ok']
  # Case 4: 有分隔符无 JSON 块
  md, cfg, info = _split_spec_and_config('# spec\n---CONFIG-JSON---\n\n（模型忘写）')
  assert cfg is None and info['has_separator']
  print('✅ 4 种切分情况全通过')
  "
  ```
- **预期结果**：打印 `✅ 4 种切分情况全通过`

---

## 用例 3：端到端管道产出 `playable_config.json`

- **前置条件**：`.env` 含有效 `MINIMAX_API_KEY`
- **执行命令**：
  ```bash
  python -m src.main inputs/example_slg.yaml --proposal P001 --no-preview
  ```
- **预期结果**：
  - 新 `outputs/<ts>/` 目录下包含：
    - `input_snapshot.yaml`
    - `creative_proposals.md` / `.yaml`
    - `playable_spec_P001.md`
    - `playable_config.json`（新增）
  - `playable_config.json` 可被 `json.load()` 解析
  - 含字段：`template_id` ∈ {TPL_TAP / TPL_DRAG / TPL_SWIPE / TPL_DRAW / TPL_CHOICE}、`params`、`slots`、`size_budget`

---

## 用例 4：冒烟测试（全量回归）

- **执行命令**：
  ```bash
  python -m tests.test_smoke --last-run
  ```
- **预期结果**：`🎉 冒烟测试全部通过`，`playable_config.json` 的深度校验通过

---

## 已知降级路径

- LLM 偶发漏输出分隔符或 JSON 坏：spec Agent 不 block，仅 warn + 跳过 JSON 文件产出
- 冒烟测试对 `playable_config.json` 缺失的处理：当前走 `EXPECTED_RUN_OUTPUTS` 严格校验，缺失会 fail。若未来允许降级，需把这一项从 `EXPECTED_RUN_OUTPUTS` 挪到独立的 soft check
