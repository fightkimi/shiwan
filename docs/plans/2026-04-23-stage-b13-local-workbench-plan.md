## 执行计划：Stage B13 · 本地最小工作台

- [x] 1. 新增本地工作台服务
  - 做什么：实现标准库 HTTP server、HTML 页面和 JSON API
  - 涉及：`src/workbench_server.py`

- [x] 2. 接入完整流程
  - 做什么：`/api/run-full` 调用 Stage A + `build_full_playable`
  - 涉及：`src/workbench_server.py`

- [x] 3. 接入已有 config 构建
  - 做什么：`/api/build-existing` 从已有 `playable_config.json` 直接构建 playable
  - 涉及：`src/workbench_server.py`

- [x] 4. 补回归测试
  - 做什么：验证页面、状态扫描、安全路径、existing config 构建
  - 涉及：`tests/test_workbench_server.py`

- [x] 5. 更新冒烟与文档
  - 做什么：更新 `tests/test_smoke.py`、`CLAUDE.md`、`DEVLOG.md`、测试记录
