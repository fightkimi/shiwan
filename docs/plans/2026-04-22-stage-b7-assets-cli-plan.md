## 执行计划：Stage B7 · 素材阶段 CLI

- [ ] 1. 新增内部素材准备主管线
  - 做什么：实现 `asset_plan` → `assets/manifest.json` 的确定性转换
  - 涉及：`src/assets_pipeline.py`
  - 验收：支持 `reuse / generate_2d / generate_3d / preset` 四类状态

- [ ] 2. 新增 CLI 入口
  - 做什么：实现 `python -m src.assets_build <playable_config.json>`
  - 涉及：`src/assets_build.py`
  - 验收：默认输出到 config 同目录下的 `assets/`

- [ ] 3. 复用文件复制
  - 做什么：若 `asset_ref` 命中资产库且源文件存在，则复制到 `assets/` 目标目录
  - 验收：单测中能真实复制一个 dummy 文件

- [ ] 4. 测试与文档
  - 做什么：补 `tests/test_assets_pipeline.py`、`docs/tests/stage-b7-assets-cli.md`
  - 验收：不联网测试通过，smoke 纳入新文件
