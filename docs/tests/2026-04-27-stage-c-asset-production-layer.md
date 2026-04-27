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

- 页面包含“生成候选”和“使用最新候选”操作。
- 原资产验收、验收清单、历史项目功能不回归。

## 用例 3：全量回归

```bash
python -m pytest tests -q
```

验收：

- 全量测试通过。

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
