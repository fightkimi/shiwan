## 技术方案：Stage B11 · assets manifest 接入代码生成

### 1. 背景与目标
- B7-B10 已经能产出 `assets/manifest.json`、复制 preset/reuse 素材，并把 `generate_2d` 任务生成 SVG 占位图。
- 但 `python -m src.build` 当前只消费 `playable_config.json` 和 slots，模板不会引用素材阶段产物。
- 本阶段目标：让代码生成阶段可读取 `assets/manifest.json`，把已就绪素材内嵌进单文件 `playable.html`。

验收标准：
- `src.build` 默认自动发现同目录 `assets/manifest.json`，也支持显式 `--assets-manifest`。
- 已生成/已复制素材能以 data URI 注入模板。
- 未生成、缺文件、3D 跳过素材不阻塞 HTML 构建。
- `TPL_QUIZ_HTML` 和 `TPL_DRAG` 至少各有一处能真实使用注入素材。

不做：
- 不接真实 Flux/SD 图片生成。
- 不做图片压缩、裁切、webp 转码。
- 不把素材复制成多文件包，仍保持单文件 playable。

### 2. 现状分析
- `src/builders/pipeline.py`：构建入口，当前只串联 template_picker / slot_filler / param_injector / html_packer。
- `src/builders/param_injector.py`：Jinja 只传入 `slots` 和 `params`。
- `templates/TPL_QUIZ_HTML/skeleton/index.html.j2`：纯 CSS/SVG 感，没有外部素材入口。
- `templates/TPL_DRAG/skeleton/index.html.j2`：拖拽卡片由 JS 动态生成，需要把素材 map 注入 JS。
- `assets/manifest.json`：已有 `asset_id / asset_role / status / output_file / actual_size_kb`。

### 3. 方案设计
整体思路：新增一个确定性 assets injector，把 manifest 中 `resolved_reuse / resolved_preset / generated_placeholder_2d` 且文件存在的资产读成 base64 data URI，作为 `assets` 变量传入 Jinja。

改动点：
- 新增 `src/builders/asset_injector.py`
  - 输入：`assets/manifest.json`
  - 输出：`assets.enabled / assets.by_id / assets.by_role / assets.summary`
  - 只内嵌可用状态，跳过 pending/missing/skipped
- 修改 `src/builders/pipeline.py`
  - 新增 `assets_manifest_path`
  - 默认发现 `config` 同目录下的 `assets/manifest.json`
  - 把 assets context 传给 render
- 修改 `src/builders/param_injector.py`
  - Jinja render 增加 `assets`
- 修改 `src/build.py`
  - 新增 `--assets-manifest`
  - 输出构建时的素材内嵌数量
- 修改模板
  - `TPL_QUIZ_HTML` 使用 `background_main / question_card / result_card`
  - `TPL_DRAG` 通过 `assets.by_id` 给拖拽卡片和目标区补图片背景

### 4. 风险与边界
- data URI 会增加 HTML 包体，仍由 `html_packer` 的模板预算兜底。
- preset 示例文件当前是占位文本，不代表真实商业素材质量。
- 若 asset_id 与模板 slots 中的 id 对不上，`TPL_DRAG` 会降级为原纯 CSS 卡片。
