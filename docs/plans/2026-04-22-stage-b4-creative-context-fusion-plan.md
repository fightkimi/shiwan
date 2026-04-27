# Stage B4 · 创意输入层升级（三源融合）· 执行计划

## 关联

- 方案：`docs/specs/2026-04-22-stage-b4-creative-context-fusion.md`
- 目标：把创意输入从“本地案例库单源”升级为“人工方向 + 联网搜索 + 本地案例库”三源融合

## 建议执行顺序

### Phase 1：先做人工方向 + creative_context（推荐先落地）

- [ ] 1. 新增 `creative_context_builder`
  - 做什么：新增 `src/creative_context_builder.py`
  - 输入：`product_brief` / `cases_library` / `human_direction`
  - 输出：结构化 `creative_context` dict
  - 验收：能在不联网情况下生成 `creative_context.yaml`

- [ ] 2. 主入口扩 CLI
  - 做什么：在 `src/main.py` 增加
    - `--creative-direction`
    - `--creative-direction-file`
  - 验收：命令行可传人工方向，且兼容老调用

- [ ] 3. 落盘中间产物
  - 做什么：在 `outputs/<ts>/` 下新增 `creative_context.yaml`
  - 验收：每次 run 可回放本轮创意输入来源

- [ ] 4. `creative_agent` 支持吃 `creative_context`
  - 做什么：改 `generate_proposals()`，优先使用 `creative_context`
  - 验收：不传 `creative_context` 时维持旧逻辑；传入时走新逻辑

- [ ] 5. 回归测试
  - 做什么：补 builder 和 agent 的不联网测试
  - 验收：人工方向能进入 prompt，且不影响旧流程

### Phase 2：再接联网搜索（接口已预留）

- [ ] 6. CLI 增加联网参数
  - 做什么：在 `src/main.py` 增加
    - `--search-web`
    - `--search-query`
  - 验收：不开 `--search-web` 不联网，开了才触发

- [ ] 7. 联网结果结构化
  - 做什么：实现 `web_findings` 的摘要和入库格式
  - 验收：`creative_context.yaml` 中有 `web_findings.items`

- [ ] 8. prompt 调整
  - 做什么：在 `prompts/creative_director.md` 或 `creative_agent` 的 user message 组装中加入显式优先级提示
  - 验收：人工方向 > 联网搜索 > 本地案例库 的顺序清晰

## 文档与沉淀

- [ ] 更新 `CLAUDE.md` 当前进度
- [ ] 新增 `docs/tests/` 对应回归文档
- [ ] 必要时补一份 `docs/decisions/` 记录为什么引入 `creative_context`

## 风险提醒

- 联网搜索实现前，先不要把 raw 网页内容直接喂给 `creative_agent`
- Phase 1 完成前，不建议同时改 prompt 大结构和联网策略，否则很难判断回归来源
