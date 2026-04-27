## 执行计划：Stage B11 · assets manifest 接入代码生成

- [x] 1. 新增 assets injector
  - 做什么：读取 `assets/manifest.json`，把可用素材转为 data URI，并按 `asset_id` / `asset_role` 建索引
  - 涉及：`src/builders/asset_injector.py`

- [x] 2. 接入 build pipeline
  - 做什么：`build_playable()` 支持自动发现或显式传入 assets manifest
  - 涉及：`src/builders/pipeline.py`、`src/builders/param_injector.py`、`src/build.py`

- [x] 3. 模板消费素材
  - 做什么：`TPL_QUIZ_HTML` 消费角色素材，`TPL_DRAG` 消费 id 映射素材
  - 涉及：`templates/TPL_QUIZ_HTML/skeleton/index.html.j2`、`templates/TPL_DRAG/skeleton/index.html.j2`

- [x] 4. 回归验证
  - 做什么：补不联网单测，跑全量 unittest / smoke / 手工闭环
  - 涉及：`tests/test_asset_injector.py`、`tests/test_build_assets_integration.py`、`tests/test_smoke.py`

- [x] 5. 文档收口
  - 做什么：更新 `CLAUDE.md` / `DEVLOG.md`
