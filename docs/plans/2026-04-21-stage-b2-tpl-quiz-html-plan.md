# Stage B2 · TPL_QUIZ_HTML · 执行计划

## 关联
- 方案：`docs/specs/2026-04-21-stage-b2-tpl-quiz-html.md`
- PRD：`docs/prds/2026-04-20-playmaker-v1.1.md`（第 6.3 / 第 8 章）

## 子任务

- [x] 1. 模板骨架 · `templates/TPL_QUIZ_HTML/`
  - 做什么：写一份能独立跑的 `index.html.j2`（开场 → 5 题问答 → 结果页 → CTA，纯内联 CSS/JS）；配 `manifest.yaml` 声明 slots schema；塞一份样例 slots 数据，浏览器打开能体验完整流程
  - 涉及：`templates/TPL_QUIZ_HTML/manifest.yaml`、`templates/TPL_QUIZ_HTML/skeleton/index.html.j2`、`templates/TPL_QUIZ_HTML/fixtures/sample_slots.json`、`templates/TPL_QUIZ_HTML/README.md`
  - 验收：`python -c "..."` 用 fixtures 渲染 index.html 打开能跑完全流程，包体 ≤ 500KB

- [x] 2. 确定性流水线 · `src/builders/`
  - 做什么：`template_picker.py`（按 template_id 定位）、`param_injector.py`（Jinja2 渲染）、`html_packer.py`（单文件输出 + 包体校验）、`pipeline.py`（串联，暴露 `build_playable(config_path, slots_override=None)`）
  - 涉及：`src/builders/__init__.py` + 上述 4 个文件
  - 验收：用 `fixtures/sample_slots.json` + 一份 minimal `playable_config.json` 跑通，产出 ≤ 500KB 的 `playable.html`，无 LLM 调用

- [x] 3. LLM L2 填槽 · `slot_filler.py`
  - 做什么：写 `prompts/slot_filler_quiz.md`（输入 creative proposal + manifest.slots schema，输出 slots JSON）；`slot_filler.py` 调 `get_provider("code_customizer").chat(...)`；复用 `---CONFIG-JSON---` 分隔符切分 + `json.loads`
  - 涉及：`prompts/slot_filler_quiz.md`、`src/builders/slot_filler.py`、`src/builders/pipeline.py`（接入）
  - 验收：给定一份 creative_proposals.yaml 和 config.json，能从 LLM 拿到合法 slots JSON 且渲染出 HTML

- [x] 4. CLI 入口 · `src/build.py`
  - 做什么：`python -m src.build <config.json> [--creative <yaml>] [--output <dir>]`，默认 config 同目录找 creative_proposals.yaml；运行结束打印 LLM 用量（复用 `_print_usage_summary`）
  - 涉及：`src/build.py`（新建）
  - 验收：对 `outputs/20260421_141442/playable_config.json` 跑通，产出 `playable.html`

- [x] 5. Prompt & smoke 小改
  - 做什么：`prompts/spec_writer.md` 的 `template_id` 枚举加 `TPL_QUIZ_HTML`；`tests/test_smoke.py` 的 `valid_tpl` 加 `TPL_QUIZ_HTML`；`templates/TPL_QUIZ_HTML/` 加入 smoke 骨架检查
  - 涉及：`prompts/spec_writer.md`、`tests/test_smoke.py`
  - 验收：冒烟通过

- [x] 6. 回归用例 + CLAUDE.md
  - 做什么：`docs/tests/stage-b2-tpl-quiz-html.md` 记录回归用例（纯渲染 / LLM 填槽 / 端到端）；更新 CLAUDE.md 进度
  - 涉及：`docs/tests/stage-b2-tpl-quiz-html.md`、`CLAUDE.md`
  - 验收：文档含可执行命令，所有用例能跑通
