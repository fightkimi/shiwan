# TPL_QUIZ_HTML 模板

测评互动类试玩广告模板 · 纯 HTML/CSS/JS，无引擎依赖。

## 适用场景

- MBTI / 人格测试类
- 命理 / 玄学抽牌类（需换 background_style=mystical）
- 恋爱人格 / 情感测评类

## 文件结构

```
TPL_QUIZ_HTML/
├── manifest.yaml              # 模板元信息 + slots schema
├── skeleton/
│   └── index.html.j2          # Jinja2 骨架（HTML/CSS/JS 全部内联）
├── fixtures/
│   └── sample_slots.json      # 可直接渲染的 MBTI 示例数据
└── README.md                  # 本文件
```

## 本地预览（不走 builder 管线，仅快速测骨架）

```bash
python -c "
from jinja2 import Template
import json, pathlib
tpl = Template(pathlib.Path('templates/TPL_QUIZ_HTML/skeleton/index.html.j2').read_text(encoding='utf-8'))
slots = json.loads(pathlib.Path('templates/TPL_QUIZ_HTML/fixtures/sample_slots.json').read_text(encoding='utf-8'))
params = {'primary_color': '#2d3748', 'accent_color': '#805ad5', 'background_style': 'morandi'}
pathlib.Path('/tmp/quiz_preview.html').write_text(tpl.render(slots=slots, params=params), encoding='utf-8')
print('open /tmp/quiz_preview.html')"
open /tmp/quiz_preview.html
```

## Slot 约束

- `title` / `subtitle`：开场钩子，短小有力，第二人称
- `questions`：5-10 题，每题 2-4 个选项，每个选项 `tag` 必须与 `results[].tag` 对应
- `results`：2-8 个结果，按 `tag` 累加计分最多的归属，平局时取 results 里先声明的
- 所有文案字数上限见 `manifest.yaml` 的 `max_length`

## 计分逻辑（JS 在 `index.html.j2` 内）

```
scores = {tag: count per selected option}
winner = argmax(scores) among QUIZ.results
tiebreak = first declared
```

## 视觉参数

| background_style | 适用 |
|---|---|
| morandi  | MBTI / 情感类（默认） |
| dark     | 严肃 / 隐藏人格类 |
| pastel   | 少女 / 恋爱类 |
| mystical | 命理 / 玄学类 |

## 包体

使用 fixtures 示例渲染后 HTML ≈ 12KB；包体约束来自 `manifest.yaml::template.max_size_mb: 1.0`，预留了大量空间给未来的内联 SVG 图标或轻量背景图。
