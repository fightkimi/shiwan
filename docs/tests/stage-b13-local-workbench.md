## 回归验证：Stage B13 · 本地最小工作台

### 验证范围
- `python -m src.workbench_server` 能启动本地页面。
- `GET /` 能返回工作台 HTML。
- `GET /api/state` 能返回 `inputs/*.yaml` 和已有 `outputs/**/playable_config.json`。
- `build_existing_from_payload()` 能从已有 config 不联网重建 playable。
- 文件预览接口不会读取 `.env` 等敏感文件。

### 已执行命令

```bash
./venv/bin/python -m unittest discover -s tests -p 'test_workbench_server.py'
./venv/bin/python -m unittest discover -s tests
./venv/bin/python -m tests.test_smoke
```

### HTTP 验证

启动服务：

```bash
./venv/bin/python -m src.workbench_server --host 127.0.0.1 --port 8765
```

验证页面和状态接口：

```bash
curl -sS http://127.0.0.1:8765/ | head -5
curl -sS http://127.0.0.1:8765/api/state
```

结果：
- `/` 返回 HTML。
- `/api/state` 返回 4 个 input 示例和已有 playable_config 列表。

### 结果
- 工作台专项：5 tests OK。
- 全量单测：26 tests OK。
- 冒烟：71 项通过。

### 剩余风险
- `/api/run-full` 是同步接口，真实 LLM 运行期间页面会等待，没有实时日志流。
- 非 fixtures 模式仍受 MiniMax provider 超时影响。
- 当前工作台是本地开发工具，不适合暴露到公网。
