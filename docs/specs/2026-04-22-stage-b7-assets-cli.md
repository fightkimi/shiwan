## 技术方案：Stage B7 · 素材阶段 CLI（assets prepare）

### 1. 背景与目标

当前系统已有三层素材相关产物：

- `assets_context.yaml`：用户已有资产库摘要
- `playable_config.json.asset_plan`：设计文档阶段产出的素材计划
- `asset_plan.yaml`：从 config 中拆出的便于单独消费的素材计划

但模块 ③“素材处理”还没有真正的命令行入口。代码生成阶段也还拿不到一份标准化的 `assets/manifest.json`。

本阶段目标：

1. 新增一个独立 CLI：`python -m src.assets_build <playable_config.json>`
2. 把 `asset_plan` 转成标准化 `assets/manifest.json`
3. 对 `source=reuse` 的素材：
   - 校验 `asset_ref` 是否存在于资产库 manifest
   - 若源文件存在，则复制到 `assets/` 目录
4. 对 `source=generate_2d / generate_3d / preset` 的素材：
   - 暂不真正生成
   - 但要在 manifest 里生成清晰的待处理任务状态

验收标准：

- CLI 成功产出 `assets/manifest.json`
- 至少支持一条 `reuse` 资产的真实复制
- manifest 中能区分：
  - `resolved_reuse`
  - `missing_asset_ref`
  - `missing_source_file`
  - `pending_generate_2d`
  - `pending_generate_3d`
  - `pending_preset`
- 无 `assets_context.yaml` 时仍可运行，只是复用能力降级

不做什么：

- 不做真实 AI 出图 / 音频生成 / 3D 处理
- 不做版权校验和 polycount 深校验
- 不做包体压缩
- 不改代码生成阶段去自动内联这些素材

### 2. 现状分析

已有基础：

- `src/asset_plan_builder.py` 可以保证 config 一定有 `asset_plan`
- `src/assets_library.py` 可以读取 `assets_library/manifest.yaml`
- `src/main.py` 已能生成 `assets_context.yaml`

缺失点：

- 没有把 `asset_plan` 落成真正的 `assets/` 目录
- 没有给代码生成阶段一份标准 `assets/manifest.json`
- `asset_ref` 目前只存在于设计文档结构，没有实际校验

### 3. 方案设计

整体思路：

- 内部主管线：`src/assets_pipeline.py`
- CLI 入口：`src/assets_build.py`
- 输入：
  - 必填：`playable_config.json`
  - 可选：`assets_context.yaml`
- 输出：
  - `assets/manifest.json`
  - `assets/prepare_report.json`
  - 若命中复用且文件存在，则复制后的真实文件

### 3.1 目录结构

```text
assets/
├── images/
├── audio/
├── fonts/
├── models/
├── fx/
├── manifest.json
└── prepare_report.json
```

### 3.2 状态模型

每条资产在 `manifest.json` 中记录：

```json
{
  "asset_id": "IMG_BG_FOG",
  "asset_role": "background_main",
  "asset_type": "2d_image",
  "source": "reuse",
  "status": "resolved_reuse",
  "asset_ref": "IMG_BG_FOG",
  "source_file": "/abs/path/assets_library/example/bg_fog.png",
  "output_file": "images/bg_fog.png",
  "description": "soft oriental ink fog background"
}
```

状态枚举：

- `resolved_reuse`
- `missing_asset_ref`
- `missing_source_file`
- `pending_generate_2d`
- `pending_generate_3d`
- `pending_preset`

### 3.3 输出目录映射

- `2d_image` / `ui_element` → `images/`
- `sfx` / `bgm` → `audio/`
- `font` → `fonts/`
- `particle_fx` → `fx/`
- `3d_character` / `3d_prop` / 其它 `3d_*` → `models/`

### 3.4 复用文件定位

当 `source=reuse` 且命中资产库 manifest：

- 读取 manifest 项的 `file`
- 相对 `manifest.yaml` 所在目录解析
- 若文件存在：复制到目标子目录
- 若文件不存在：标记 `missing_source_file`

### 4. 实施计划

1. 新增 `assets_pipeline.py`
2. 新增 CLI `assets_build.py`
3. 补回归测试
4. 更新 smoke / 文档 / 样例

### 5. 风险与边界

风险：

- 真实资产库中可能只有 manifest 没有文件
  - 缓解：状态清晰标记，不假装成功
- `asset_ref` 可能引用预置素材库而非用户资产库
  - 缓解：本阶段先只对用户资产库做真实校验，preset 走 `pending_preset`
- 未来生成阶段引入后，状态模型可能扩展
  - 缓解：本阶段 manifest 字段尽量稳定，新增字段向后兼容
