## 技术方案：Stage B10 · 最小 2D 占位生成器

### 1. 背景与目标

Stage B9 之后，素材阶段已经能产出：

- `assets/manifest.json`
- `assets/prepare_report.json`
- `assets/generation_tasks.json`

但 `generate_2d` 仍然只是任务，不会真正出文件。为了打通“素材阶段出文件”的最小闭环，本阶段引入一个**占位 2D 生成器**：

- 不接真实 Flux / SD
- 直接把 `generate_2d` 任务生成成 SVG 占位图
- 同步回写 `assets/manifest.json`

本阶段目标：

1. 新增 CLI：`python -m src.assets_generate <generation_tasks.json>`
2. 对 `generate_2d` 任务输出 SVG 占位素材
3. 回写 `assets/manifest.json` 中对应条目的状态和输出文件
4. 产出 `assets/generation_results.json`

验收标准：

- `generate_2d` 任务会真实落地文件
- `manifest.json` 中对应资产状态更新为已生成
- `generate_3d` 任务暂不生成，但会清晰标记为跳过

不做什么：

- 不调用任何外部图像模型
- 不生成 webp 真图
- 不处理音频和 3D 真生成

### 2. 方案设计

输入：

- `assets/generation_tasks.json`
- 同目录 `assets/manifest.json`

输出：

- SVG 文件
- `assets/generation_results.json`
- 更新后的 `assets/manifest.json`

### 2.1 状态约定

- `generate_2d` 成功 → `generated_placeholder_2d`
- `generate_3d` 暂不支持 → `skipped_generate_3d`

### 2.2 文件策略

由于当前环境没有图片库依赖，MVP 阶段先输出 SVG：

- 若任务目标是 `images/card.webp`
- 实际生成 `images/card.svg`
- 同步把 manifest 里的 `output_file` 回写为 `.svg`

这样浏览器可直接预览，且文件尺寸很小，适合后续调试。

### 2.3 SVG 风格

占位图包含：

- 背景渐变
- 核心颜色条（取 `brand_colors`）
- 资产类型 / 资产 ID / 描述文本
- style_hint 小标签

目标是“够看、够区分、能走通管线”，不是高保真设计稿。

### 3. 风险与边界

- SVG 不是最终交付格式，只是占位
- 后续接真实生成器时，需要把 `generated_placeholder_2d` 迁到正式生成状态
