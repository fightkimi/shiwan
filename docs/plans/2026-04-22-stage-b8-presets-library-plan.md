## 执行计划：Stage B8 · preset 素材库接入

- [ ] 1. 新增 preset manifest 与样例素材
  - 做什么：建立 `presets/manifest.yaml` 和少量示例文件
  - 验收：manifest 可被读取，样例文件存在

- [ ] 2. 新增 `presets_library.py`
  - 做什么：实现 preset manifest 读取和索引构建
  - 验收：不联网单测可按 ID 查到 preset

- [ ] 3. 接入 `assets_pipeline.py`
  - 做什么：`source=preset` 时查表并复制
  - 验收：状态覆盖 `resolved_preset / missing_preset_ref / missing_preset_file`

- [ ] 4. 测试与文档
  - 做什么：更新 `test_assets_pipeline.py`、`test_smoke.py`、阶段测试文档
  - 验收：smoke 和单测通过
