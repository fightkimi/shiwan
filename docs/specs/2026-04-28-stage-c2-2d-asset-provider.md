# Stage C2 · 2D 素材生成服务接入

## 背景

当前工作台已经可以生成试玩广告、产出素材清单，并支持用户上传正式素材。但系统生成的占位素材只能用于流程验收，无法满足对外交付的视觉质量要求。下一步需要把外部 2D 图像模型接入为可控的素材候选来源。

## 目标

- 在资产生产层新增 2D 图像生成 provider。
- 工作台资产验收页允许选择素材生成方式。
- 生成结果只进入候选区，不自动覆盖正式素材。
- 用户仍通过“使用候选”或“上传正式素材”完成最终确认。

## 现状

- `local_mock` provider 用于本地占位候选，适合无外部服务的演示流程。
- `manifest.json` 已支持 candidates、selected_candidate、uploaded_asset 等状态。
- 工作台已支持上传正式素材，并能在资产变更后自动重建预览。

## 方案

新增 `image_2d_http` provider：

- 使用 OpenAI-compatible 图像生成接口。
- 通过 `.env` 配置 `PLAYMAKER_IMAGE_API_URL`、`PLAYMAKER_IMAGE_API_KEY`、`PLAYMAKER_IMAGE_MODEL`。
- 请求返回支持 `data[0].b64_json`、`data[0].url`、`data:image/*;base64`。
- `PLAYMAKER_IMAGE_SIZE=auto` 时按资产用途选择尺寸：背景默认 `1024x1792`，UI/道具默认 `1024x1024`。
- 生成文件写入 `assets/candidates/<asset_id>/`。
- 候选写回 `quality_status`、`quality_label`、`quality_notes` 和 `size_kb`，用于工作台验收展示。
- 对 3D、音频资产直接拒绝，避免错误调用图像模型。

工作台改动：

- `/api/state` 返回 `asset_providers`。
- 资产验收页新增“素材生成方式”选择。
- “生成候选”使用当前选择的 provider。
- 候选卡片展示“可用/需复核”等基础质量状态。
- 默认仍为“系统生成”，保证未配置外部服务时工作台可用。

## 风险边界

- 该阶段不承诺生成素材质量稳定，只完成产品化接入链路。
- 不直接调用具体供应商 SDK，先使用 HTTP 兼容接口，降低切换成本。
- 不自动覆盖 playable 中的资产，避免低质量模型图污染交付稿。
- 当前只做格式、体积、文件存在性等基础检查，不判断画面审美和品牌一致性。

## 后续

- 增加候选评分和人工验收备注。
- 增加更细的资产规格，例如按钮透明底、icon 安全边距、结果页插画横竖版。
- 3D 资产继续走“预设库 + 上传 + 外部生成服务”双轨。
