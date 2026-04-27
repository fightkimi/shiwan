## 技术方案：Stage B8 · preset 素材库接入

### 1. 背景与目标

Stage B7 已经有素材阶段 CLI，但 `source=preset` 仍然统一落成 `pending_preset`。这意味着：

- 预置音效、字体、基础 UI 这类“系统自带素材”还不能真正被解析
- `asset_ref` 虽然允许写 preset ID，但当前没有查表能力

本阶段目标：

1. 新增本地 `presets/manifest.yaml`
2. 素材 CLI 支持查 preset ID
3. 若 preset 文件存在，则复制到 `assets/` 并标记 `resolved_preset`
4. 若缺失则清晰标记：
   - `missing_preset_ref`
   - `missing_preset_file`

验收标准：

- `source=preset` + `asset_ref` 命中时，真实复制成功
- `source=preset` + `asset_ref` 缺失时，不再只报 `pending_preset`
- 无 preset manifest 时，老路径仍可运行

### 2. 现状分析

已有：

- `assets_pipeline.py` 已支持 `reuse` 查用户资产库并复制
- `asset_plan` 已允许 `source=preset` + `asset_ref`

缺失：

- 没有 `presets/manifest.yaml`
- 没有 preset 查表逻辑

### 3. 方案设计

整体思路：

- 新增 `src/presets_library.py`
  - 读取 `presets/manifest.yaml`
  - 建立按 `id` 查表索引
- `assets_pipeline.py`
  - 新增 `presets_manifest_path` 参数
  - `source=preset` 时查 preset 索引

### 3.1 状态模型扩展

- `resolved_preset`
- `missing_preset_ref`
- `missing_preset_file`
- 保留 `pending_preset`
  - 仅用于没有 `asset_ref`、纯等待后续选择 preset 的情况

### 3.2 目录结构

```text
presets/
├── manifest.yaml
├── audio/
├── fonts/
└── images/
```

MVP 阶段先放极少量样例素材，重点验证链路，不追求数量。

### 4. 风险与边界

- repo 内预置素材目前只是 MVP 示例，不代表真实商用品质
- 真正的 preset 策略、版权和包体优化后续再补
