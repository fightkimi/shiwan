# 创意库与素材 mock 体验升级 · 回归用例

## 用例 1：创意库读取

```bash
python -m unittest tests.test_creative_library
```

验收：

- 至少能读取 5 条创意。
- 每条创意包含目标用户与表现指标。
- 工作台摘要按点击指数降序展示。

## 用例 2：工作台页面结构

```bash
python -m unittest tests.test_workbench_server
```

验收：

- 页面包含“创意库”。
- 页面包含 `creativeLibraryList` 容器。
- 原有生成、打开历史项目、客户预览入口不丢失。

## 用例 3：素材 mock 生成

```bash
python -m unittest tests.test_assets_generator
```

验收：

- `generate_2d` 任务能生成 SVG。
- SVG 包含 `MOCK ASSET` 和按角色推导的版式名称。
- SVG 不再包含醒目的 `PLACEHOLDER` 文案。

## 用例 4：全量回归

```bash
python -m pytest tests -q
```

验收：

- 全量测试通过。
