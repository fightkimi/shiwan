# 本地 3D GLB 占位生成器 · 回归用例

## 用例 1：素材生成器单测

```bash
python -m unittest tests.test_assets_generator
```

验收：

- `generate_2d` 继续生成 SVG。
- `generate_3d` 生成 `.glb` 文件。
- GLB 文件头为 `glTF`。
- GLB JSON 中包含 `playmaker_procedural_mock` 标记。
- 3D 占位模型由多个 primitive 组成，而不是单个三角形。
- 同时生成 `previews/*_preview.svg`，manifest 中写入 `preview_file`。
- manifest 中 3D 资产状态为 `generated_placeholder_3d`。

## 用例 2：3D playable 一键闭环

构造 `TPL_3D_ISO_FARM` config 后运行 `build_full_playable()`。

验收：

- `generation.summary.generated_placeholder_3d > 0`。
- `assets/models/*.glb` 存在。
- `assets/previews/*_preview.svg` 存在，数量与 3D mock 资产一致。
- `playable.html` 成功生成。

## 用例 3：全量回归

```bash
python -m pytest tests -q
```

验收：

- 全量测试通过。
