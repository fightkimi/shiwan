## 执行计划：Stage B12 · 一键串联 playable 构建 CLI

- [x] 1. 新增聚合 pipeline
  - 做什么：实现 `build_full_playable()`，串联素材准备、占位生成、HTML 构建
  - 涉及：`src/playable_pipeline.py`

- [x] 2. 新增 CLI
  - 做什么：实现 `python -m src.playable_build <playable_config.json>`
  - 涉及：`src/playable_build.py`

- [x] 3. 补回归测试
  - 做什么：用临时目录和 fixtures 验证一键构建闭环
  - 涉及：`tests/test_playable_pipeline.py`

- [x] 4. 更新冒烟与文档
  - 做什么：更新 `tests/test_smoke.py`、`CLAUDE.md`、`DEVLOG.md`、测试文档

- [x] 5. 验证
  - 做什么：跑新增单测、全量单测、冒烟、手工 CLI
