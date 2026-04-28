# Stage C2 · 2D 素材生成服务验证记录

## 验证目标

- `image_2d_http` provider 能被资产生产层注册。
- 未配置外部图像服务时返回清晰错误。
- 模拟 HTTP 图像接口返回 `b64_json` 时能生成候选文件。
- 模拟 HTTP 图像接口返回图片 `url` 时能下载并写入候选文件。
- 候选素材写回基础质量状态，工作台可展示“可用/需复核”。
- 工作台能展示素材生成方式，并将选择传给候选生成接口。

## 自动化用例

```bash
./venv/bin/python -m pytest tests/test_asset_production.py tests/test_workbench_server.py -q
./venv/bin/python -m pytest tests -q
```

## 手动验收路径

1. 启动工作台：

```bash
./venv/bin/python -m src.workbench_server
```

2. 打开“资产验收”。
3. 选择一个已生成项目。
4. 在“素材生成方式”中选择：

- `系统生成`：不依赖外部服务，应该能生成候选。
- `2D 图像生成服务`：需要 `.env` 配置完整，否则应该提示缺少配置。

5. 点击某个 2D/UI 资产的“生成候选”。
6. 选择候选或上传正式素材后，预览应自动刷新。

## 环境变量

```env
PLAYMAKER_IMAGE_API_URL=https://api.example.com/v1/images/generations
PLAYMAKER_IMAGE_API_KEY=your_image_api_key_here
PLAYMAKER_IMAGE_MODEL=your_image_model_here
PLAYMAKER_IMAGE_SIZE=auto
PLAYMAKER_IMAGE_RESPONSE_FORMAT=b64_json
PLAYMAKER_IMAGE_TIMEOUT_SECONDS=120
```

## 注意事项

- 当前已验证 OpenAI-compatible `b64_json` 和 `url` 两种返回格式。
- 该 provider 不处理 3D 模型和音频资产。
- 模型输出只是候选素材，不会自动写入正式交付稿。
