# 阶段 A 尾巴清理 · 执行计划

## 关联
- 方案：`docs/specs/2026-04-20-stage-a-tail-cleanup.md`
- PRD：`docs/prds/2026-04-18-playmaker-v1.md`

## 子任务

- [x] 1. 产品画像 Schema 兼容层
  - 做什么：在 `src/utils.py` 新增 `normalize_product_brief(raw)`，把旧字段映射到 PRD 5.3 新字段
  - 涉及：`src/utils.py`（新增函数）、`src/main.py`（load_yaml 后调用）
  - 验收：旧 YAML 和新 YAML 走同一条路径，内部字段统一

- [x] 2. example_slg.yaml 按 PRD 5.3 重写
  - 做什么：原文件重命名为 `example_slg_legacy.yaml`，新 example 用 PRD 5.3 字段
  - 涉及：`inputs/example_slg.yaml`（重写）、`inputs/example_slg_legacy.yaml`（备份）
  - 验收：两份文件都能被 `normalize_product_brief()` 正确处理

- [x] 3. spec_writer.md prompt 追加 JSON 配置输出
  - 做什么：在 prompt 末尾追加"先 Markdown 再分隔符再 JSON"的输出约束
  - 涉及：`prompts/spec_writer.md`
  - 验收：LLM 输出确实含 `---CONFIG-JSON---` 分隔符和合法 JSON 块

- [x] 4. spec_agent.py 切分 + 写 `playable_config.json`
  - 做什么：实现 `_split_spec_and_config(raw)`，md 部分照旧写，JSON 部分解析后写 `playable_config.json`
  - 涉及：`src/spec_agent.py`（改 `generate_spec`、新增切分函数）、`src/main.py`（更新产出打印）
  - 验收：`outputs/<ts>/playable_config.json` 存在且可 `json.load()`，失败时 warn 不 block

- [x] 5. 冒烟测试扩充 + 回归用例文档
  - 做什么：`tests/test_smoke.py` 的 `EXPECTED_RUN_OUTPUTS` 增加 `playable_config.json`；新增 `docs/tests/stage-a-tail-cleanup.md` 记录回归用例
  - 涉及：`tests/test_smoke.py`、`docs/tests/stage-a-tail-cleanup.md`
  - 验收：smoke test 通过，回归用例文档包含可执行命令

- [x] 6. 端到端验证并更新 CLAUDE.md 进度
  - 做什么：跑完整管道 + smoke test，把阶段 A 尾巴清理写入 CLAUDE.md 进度
  - 涉及：`CLAUDE.md`
  - 验收：`python -m src.main inputs/example_slg.yaml --no-preview` 跑通，所有产出齐全
