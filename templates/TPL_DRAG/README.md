# TPL_DRAG 模板

拖拽归位 / 拖拽匹配类试玩广告模板 · 纯 HTML/CSS/JS，无引擎依赖。

## 适用场景

- 拖拽物体到对应目标区
- 分类放置 / 归位修复 / 急救分拣 / 餐品派送
- “差一点放错”的 near-miss 型情绪设计

## 文件结构

```
TPL_DRAG/
├── manifest.yaml
├── skeleton/
│   └── index.html.j2
├── fixtures/
│   └── sample_slots.json
└── README.md
```

## 运行方式

```bash
python -m src.build /tmp/drag_config.json --use-fixtures --output /tmp/drag_demo
open /tmp/drag_demo/playable.html
```

如果 `/tmp/drag_config.json` 不存在，可先写最小 config：

```json
{"template_id":"TPL_DRAG","params":{}}
```

## Slot 要点

- `draggable_items` 与 `target_zones` 数量必须一致
- 双方 `match_key` 集合必须一一对应
- `label` 尽量短，让用户一眼就知道该拖什么
- `hint` 是目标区的辅助提示，帮助 30-60 秒广告内快速完成

## 包体

fixtures 示例渲染后通常只有十几 KB。`manifest.yaml` 预留上限 1.5MB，方便后续内联更多 SVG、背景或音效描述字段。
