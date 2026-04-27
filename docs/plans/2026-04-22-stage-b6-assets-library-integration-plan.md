## 执行计划：Stage B6 · assets_library 最小接入

- [ ] 1. 新增 `assets_library` 解析模块
  - 做什么：支持相对路径解析、manifest 轻量校验、摘要构建
  - 涉及：`src/assets_library.py`
  - 验收：单测能覆盖相对路径 + 摘要生成

- [ ] 2. 主入口接入
  - 做什么：从 `product_brief.assets_library` 自动加载，落盘 `assets_context.yaml`
  - 涉及：`src/main.py`
  - 验收：无资产库路径时不影响老流程；有路径时能打印加载结果

- [ ] 3. 创意与 spec 链路注入
  - 做什么：`creative_context_builder` 加 `assets_library` 节点；`spec_agent` user message 注入资产库摘要
  - 验收：不联网测试能看到消息内包含资产 ID / style_hint

- [ ] 4. 样例与测试
  - 做什么：新增 `assets_library/example_quiz/manifest.yaml` 和 `inputs/example_quiz_assets.yaml`，补单测和回归文档
  - 验收：相关测试通过，样例路径可被解析

- [ ] 5. 文档沉淀
  - 做什么：更新 `CLAUDE.md` / `DEVLOG.md`
  - 验收：当前进度与新增样例同步
