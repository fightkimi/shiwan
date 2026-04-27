## 执行计划：Stage B5 · 素材规划契约（asset_plan）

- [ ] 1. 补 prompt 契约
  - 做什么：在 `prompts/spec_writer.md` 的 JSON 示例和规则中新增 `asset_plan`
  - 验收：prompt 明确要求输出 `asset_id / asset_role / asset_type / source / usage`

- [ ] 2. 新增 `asset_plan_builder`
  - 做什么：实现显式 `asset_plan` 归一化和从旧 `slots` 的兜底推导
  - 涉及：`src/asset_plan_builder.py`
  - 验收：不联网单测能覆盖“显式声明”和“旧 slots 推导”两条路径

- [ ] 3. 接入 `spec_agent`
  - 做什么：在写 `playable_config.json` 前自动补全 `asset_plan`；额外写 `asset_plan.yaml`
  - 涉及：`src/spec_agent.py`
  - 验收：`generate_spec()` 返回值包含 `asset_plan_path`

- [ ] 4. 更新主入口和 smoke
  - 做什么：`src/main.py` 在汇总里显示 `asset_plan.yaml`；`tests/test_smoke.py` 检查新模块和新字段
  - 验收：冒烟测试通过，且对老模板链路无破坏

- [ ] 5. 文档与回归
  - 做什么：补 `docs/tests/stage-b5-asset-plan-contract.md`，更新 `CLAUDE.md` / `DEVLOG.md`
  - 验收：相关文档完整，命令可直接复用
