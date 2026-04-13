# 试玩广告创意生成 Agent 工具 MVP v0.1

为游戏厂商生成试玩广告（Playable Ads）的创意方案和设计文档的 Python 命令行工具。

## 功能

- 输入产品画像 → 创意 Agent 产出 3 套创意方案
- 人工选定一套 → 设计文档 Agent 产出详细可玩切片设计文档
- 同时生成静态 HTML 预览页用于可视化展示

## 使用方式

```bash
python src/main.py --input inputs/example_slg.yaml
```

## 环境准备

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 填入你的 ANTHROPIC_API_KEY
```
