## 技术方案：Stage B13 · 本地最小工作台

### 1. 背景与目标
- 当前完整链路已经能在 CLI 跑通：
  - Stage A：`src.main` 生成 `creative_proposals / playable_config`
  - Stage B/C：`src.playable_build` 生成 `assets / playable.html`
- 但用户希望在“工作台页面”上验证整个流程。
- 当前仓库没有 Web 工作台实现，因此本阶段补一个最小本地页面。

验收标准：
- `python -m src.workbench_server` 能启动本地服务。
- 页面可选择 `inputs/*.yaml`，触发 Stage A + 一键构建。
- 页面可选择已有 `outputs/**/playable_config.json`，只跑一键构建。
- 页面能展示关键产物链接，并用 iframe 预览 `playable.html`。
- 不引入新 Web 框架依赖。

不做：
- 不做登录、多用户、数据库、任务队列。
- 不做异步进度推送，先同步等待接口返回。
- 不做复杂资产上传 UI。

### 2. 现状分析
- `src.main.run_pipeline()` 已能被 Python 函数调用。
- `src.playable_pipeline.build_full_playable()` 已能一键生成素材和 HTML。
- 仓库没有 `src/workbench_server.py`。
- `requirements.txt` 没有 Web 框架，MVP 阶段也明确避免复杂框架。

### 3. 方案设计
新增 `src/workbench_server.py`，基于 Python 标准库：
- `ThreadingHTTPServer`
- `BaseHTTPRequestHandler`

路由：
- `GET /`
  - 返回单页工作台 HTML。
- `GET /api/state`
  - 返回可选 input YAML 和已有 playable_config 列表。
- `POST /api/run-full`
  - 输入：`input_path / proposal_id / creative_direction / use_fixtures`
  - 行为：调用 `run_pipeline(..., skip_preview=True)`，再调用 `build_full_playable()`。
- `POST /api/build-existing`
  - 输入：`config_path / use_fixtures`
  - 行为：基于已有 `playable_config.json` 重新构建素材和 playable。
- `GET /view?path=...`
  - 安全读取项目内 HTML，供 iframe 预览。
- `GET /api/file?path=...`
  - 读取文本产物，便于页面查看 JSON/YAML/MD。

安全边界：
- 所有路径必须 resolve 后位于项目根目录下。
- 只服务本地 `127.0.0.1`。
- 文件预览只允许项目内文件。

### 4. UI 方向
- 风格：控制台/导演台，深色墨绿底 + 琥珀高亮。
- 结构：左侧输入与运行，中间状态与产物，右侧 iframe 预览。
- 目标：让 PM 能一眼看懂“当前跑到哪、产物在哪、预览长什么样”。

### 5. 风险与边界
- 同步接口在 LLM 调用期间会等待几十秒到数分钟，浏览器页面会显示 loading，但没有实时日志。
- 非 fixtures 构建会调用 LLM，仍可能受 provider 超时影响。
- 工作台是本地开发工具，不作为生产 Web 服务。
