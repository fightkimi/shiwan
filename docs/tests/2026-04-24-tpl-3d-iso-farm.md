# TPL_3D_ISO_FARM · 回归用例

## 用例 1：3D 模板 fixtures 构建

```bash
python -m unittest tests.test_3d_iso_farm_template_pipeline
```

验收：

- `TPL_3D_ISO_FARM` 可以通过 fixtures 构建 `playable.html`。
- HTML 中包含等距场景、机器、动物和 Install CTA。
- slot 校验会拒绝不完整的 3D 场景数据。

## 用例 2：3D asset_plan 兜底

同一测试文件覆盖 `asset_plan_builder.ensure_asset_plan()`。

验收：

- 模板为 `TPL_3D_ISO_FARM` 且没有显式 `asset_plan` 时，会自动推导：
  - `environment_ground`
  - `machine_prop`
  - `player_avatar`
  - `fence_prop`
  - `animal_actor`
- 推导出的 3D 资产类型包含 `3d_model`。

## 用例 3：全量回归

```bash
python -m pytest tests -q
```

验收：

- 全量测试通过。
