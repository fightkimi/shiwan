## 技术方案：Stage C · Asset Production Layer

### 1. 背景与目标

当前素材阶段已经能生成本地 mock 2D / 3D 占位资产，并在工作台里进行资产验收。但这些 mock 不能直接作为正式交付美术，下一步需要建立一层“资产生产能力”，把外部 2D/3D 生成模型、预设库和人工替换统一到可控流程里。

本阶段目标：

- 建立 `AssetProvider` 抽象，后续接不同 2D/3D 服务时不改工作台主流程。
- 先落地本地可跑的候选生成 provider，把候选写入 `assets/candidates/`。
- 支持从候选中选择一个资产，写回 `assets/manifest.json`，使 mock 资产可被替换。
- 工作台资产验收页增加“生成候选 / 使用候选”的操作入口。

### 2. 现状分析

- `src/assets_generator.py`：当前负责 mock 2D SVG 和 mock 3D GLB 生成。
- `src/assets_pipeline.py`：负责生成 `assets/manifest.json` 和 `generation_tasks.json`。
- `src/workbench_server.py`：已有资产验收 API，可读取 manifest 并生成验收报告。
- `src/workbench_static/index.html`：已有资产验收页，可按项目查看资产、缩略图和验收状态。
- `presets/manifest.yaml`：已有预设资产索引，但还没有“候选生成 / 选择候选”交互。

### 3. 方案设计

本轮采用最小闭环：

- 新增 `src/asset_providers/`：
  - `base.py`：定义 `AssetCandidate` 和 `AssetProvider`。
  - `local_mock.py`：使用现有 mock 生成能力生成 2D/3D 候选。
  - `registry.py`：按 provider 名称获取实现。
- 新增 `src/asset_production.py`：
  - `generate_candidates_for_asset()`：读取项目 manifest，为指定 asset 生成候选。
  - `select_candidate_for_asset()`：把候选复制/登记为正式选中素材，并回写 manifest。
- 工作台新增 API：
  - `POST /api/assets/generate-candidates`
  - `POST /api/assets/select-candidate`
- 工作台资产卡片新增：
  - `生成候选`
  - `使用最新候选`

### 4. 风险与边界

- 本轮不接真实外部 2D/3D API，只先完成 provider 抽象和可跑通的本地候选链路。
- 本轮不做文件上传 UI；后续可以作为 `upload_provider` 接入。
- 候选素材仍是 mock，但路径、manifest、选择逻辑与未来真实模型输出保持一致。
- 真实模型接入前仍需定义每类资产的尺寸、透明背景、GLB 面数、贴图和包体预算。

### 5. 验收标准

- 能为指定 asset 生成候选文件到 `assets/candidates/<asset_id>/`。
- manifest 中对应资产记录新增 `candidates`。
- 可以选择某个候选并回写为当前 `output_file`。
- 工作台资产验收页能触发生成候选和使用候选。
- 全量测试通过。
