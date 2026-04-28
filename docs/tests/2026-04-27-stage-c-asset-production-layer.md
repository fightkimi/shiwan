# Stage C · Asset Production Layer 回归用例

## 用例 1：候选生成与选择单测

```bash
python -m unittest tests.test_asset_production
```

验收：

- 2D 资产可生成候选到 `assets/candidates/<asset_id>/`。
- 3D 资产候选同时生成 `.glb` 和 `_preview.svg`。
- 选择候选后 manifest 中该资产状态变为 `selected_candidate`。

## 用例 2：工作台回归

```bash
python -m unittest tests.test_workbench_server
```

验收：

- 页面包含“生成 3 个候选”“候选素材”“使用最新候选”操作。
- 页面包含“上传正式素材”操作。
- 后端会把 manifest 中的候选补齐为前端可直接预览的 `path` / `preview_path` / `exists` / `selected` 字段。
- 资产卡片可以展示多个候选缩略图，并支持选择任意候选，而不是只能使用最新候选。
- 上传正式素材后，manifest 中该资产状态变为 `uploaded_asset`。
- 上传正式素材或使用候选后，工作台会自动重建预览页。
- 原资产验收、验收清单、历史项目功能不回归。

## 用例 3：全量回归

```bash
python -m pytest tests -q
```

验收：

- 全量测试通过。

## 用例 3.1：预设素材自动兜底

```bash
python -m pytest tests/test_assets_pipeline.py -q
```

验收：

- `source=preset` 但缺少 `asset_ref` 时，会按素材类型、描述和 tags 自动匹配可用预设。
- `source=preset` 且 `asset_ref` 写了不存在的 ID 时，也会尝试自动兜底到可用预设。
- 拖拽音效类资产不再因为 LLM 写出 `SFX_02` 之类的临时 ID 而落成 `missing_preset_ref`。

## 用例 4：真实工作台 API

```bash
curl -sS -X POST http://127.0.0.1:8765/api/assets/generate-candidates \
  -H 'Content-Type: application/json' \
  -d '{"config_path":"outputs/workbench/20260427_125553/playable_config.json","asset_id":"OBJ_SHARD","provider":"local_mock","count":2}'
```

```bash
curl -sS -X POST http://127.0.0.1:8765/api/assets/select-candidate \
  -H 'Content-Type: application/json' \
  -d '{"config_path":"outputs/workbench/20260427_125553/playable_config.json","asset_id":"OBJ_SHARD","candidate_id":"obj_shard_cand_01"}'
```

验收：

- 生成候选接口返回 `candidates`。
- 选择候选接口返回 `selected_candidate` 后的资产状态。
- 工作台资产验收页刷新后能看到候选数量与已选候选状态。

## 用例 5：上传正式素材

```bash
python -m pytest tests/test_asset_production.py tests/test_workbench_server.py -q
```

验收：

- `upload_asset_for_manifest()` 会把文件保存到 `assets/uploads/<asset_id>/`。
- manifest 中对应资产状态变为 `uploaded_asset`。
- 图片类素材会自动成为可预览素材。
- 工作台页面包含 `/api/assets/upload` 和“上传正式素材”入口。
- 工作台页面包含 `rebuildPreviewAfterAssetChange`，上传后会自动刷新 playable 预览。
