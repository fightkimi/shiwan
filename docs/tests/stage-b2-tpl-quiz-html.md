# Stage B2 · TPL_QUIZ_HTML 回归用例

对应方案：`docs/specs/2026-04-21-stage-b2-tpl-quiz-html.md`
对应计划：`docs/plans/2026-04-21-stage-b2-tpl-quiz-html-plan.md`

> 所有命令在项目根目录执行，假设已 `source venv/bin/activate` 且 `.env` 配好 `MINIMAX_API_KEY`。

---

## 用例 1：模板骨架自包含可跑（纯渲染，不联网）

**场景**：验证 `templates/TPL_QUIZ_HTML/` 的 Jinja2 骨架 + fixtures 能独立渲染出完整 HTML，浏览器打开能走完 "开场 → 答题 → 结果 → CTA" 全流程。

**前置条件**：
- `templates/TPL_QUIZ_HTML/skeleton/index.html.j2` 存在
- `templates/TPL_QUIZ_HTML/fixtures/sample_slots.json` 存在

**执行命令**：

```bash
python3 -c "
import json
from src.builders import build_playable
r = build_playable(
    config_path='/tmp/b2_test/playable_config.json',
    use_fixtures=True,
    output_dir='/tmp/b2_test',
)
print(r)
"
open /tmp/b2_test/playable.html
```

（如果 `/tmp/b2_test/playable_config.json` 不存在，先写一个最小 config：`{"template_id":"TPL_QUIZ_HTML","params":{}}`）

**预期结果**：
- 返回 `slots_source == "fixtures"`
- 产物 `playable.html` 体积 ≤ 500KB（实测 ~13KB）
- 浏览器打开能：看到封面 → 点 "开始" → 答完 5 题 → 看到结果卡片 → 看到 CTA 按钮

---

## 用例 2：确定性管线最小闭环（无 LLM）

**场景**：验证 `src/builders/pipeline.py` 的 `build_playable()` 在 `slots_override` 模式下的纯确定性路径。

**执行命令**：

```bash
python3 -c "
import json
from pathlib import Path
from src.builders import build_playable

# 构造最小 config
cfg_dir = Path('/tmp/b2_min')
cfg_dir.mkdir(exist_ok=True)
(cfg_dir / 'playable_config.json').write_text(json.dumps({
    'template_id': 'TPL_QUIZ_HTML',
    'params': {'primary_color': '#1a202c', 'background_style': 'dark'}
}), encoding='utf-8')

override = json.loads(Path('templates/TPL_QUIZ_HTML/fixtures/sample_slots.json').read_text(encoding='utf-8'))
r = build_playable(
    config_path=str(cfg_dir / 'playable_config.json'),
    slots_override=override,
    output_dir=str(cfg_dir),
)
print('size_kb:', r['size_kb'], 'source:', r['slots_source'])
assert r['slots_source'] == 'override'
assert r['size_kb'] <= 500
print('✅ 确定性管线 OK')
"
```

**预期结果**：打印 `✅ 确定性管线 OK`，产物 `/tmp/b2_min/playable.html` 存在。

---

## 用例 3：LLM 填槽端到端（联网，费 ~$0.002）

**场景**：验证 `src/build.py` CLI 能调 MiniMax 填槽并渲染出 HTML；验证 LLM 输出的 slots 通过 `_validate_slots` 结构校验。

**前置条件**：
- `.env` 的 `MINIMAX_API_KEY` 有效
- 预算可接受单次运行 ≤ $0.01

**执行命令**：

```bash
mkdir -p /tmp/b2_e2e
cat > /tmp/b2_e2e/playable_config.json <<'EOF'
{
  "template_id": "TPL_QUIZ_HTML",
  "params": {"primary_color": "#2d3748", "background_style": "mystical"},
  "selected_proposal": {
    "proposal_id": "P001",
    "title": "前世命格测试",
    "emotion_tone": "神秘、治愈、窥探自我",
    "target_user": "对命理玄学感兴趣的 25-40 岁都市用户",
    "hook": "3 道题揭晓你的前世身份"
  }
}
EOF
python3 -m src.build /tmp/b2_e2e/playable_config.json --output /tmp/b2_e2e
open /tmp/b2_e2e/playable.html
```

**预期结果**：
- 终端出现 `🧩 slot_filler 调用 minimax 填槽中...` 和 `✅ 解析成功：N 题 · M 个结果`
- 构建完成打印 `slots 来源：llm`
- 产物 `playable.html` ≤ 1MB，浏览器能跑完整流程
- 末尾 `💰 LLM 用量汇总` 显示单次开销 < $0.01

---

## 用例 4：CLI `--use-fixtures` 跳过 LLM

**场景**：回归用、调试用。验证 `--use-fixtures` 标记完全不触发任何 LLM 调用。

**执行命令**：

```bash
python3 -m src.build /tmp/b2_e2e/playable_config.json --use-fixtures --output /tmp/b2_fx
```

**预期结果**：
- 终端 `slots 来源：模板 fixtures（跳过 LLM）`
- `💰 LLM 用量汇总` 不打印（没有任何 provider 被调用）

---

## 用例 5：包体预算超限保护

**场景**：验证 `html_packer.PackageSizeExceededError` 会拦住失控的大包。

**执行命令**（手工制造超限）：

```bash
python3 -c "
from pathlib import Path
from src.builders.html_packer import pack_html, PackageSizeExceededError
huge = 'x' * (2 * 1024 * 1024)  # 2MB
manifest = {'template': {'max_size_mb': 1.0}}
try:
    pack_html(huge, Path('/tmp'), manifest)
    print('❌ 应该抛异常但没抛')
except PackageSizeExceededError as e:
    print('✅ 正确拦截：', e)
"
```

**预期结果**：打印 `✅ 正确拦截：❌ 包体超预算：...`

---

## 用例 6：冒烟测试（骨架完整性）

**执行命令**：

```bash
python3 -m tests.test_smoke
```

**预期结果**：`🎉 冒烟测试全部通过`，包含 `templates/TPL_QUIZ_HTML/` 三文件、`src/builders/` 全部、`src/build.py`、`prompts/slot_filler_quiz.md` 的存在性检查。

---

## 用例 7：测评类模板路由回归（2026-04-22 新增）

**场景**：验证同一个命理测评 brief 在 prompt 修正后，不会再被误路由到 `TPL_TAP` / `TPL_DRAW`；Stage A 必须稳定产出 `template_id = TPL_QUIZ_HTML`。

**输入**：
- `inputs/example_quiz.yaml`

**执行命令**：

```bash
python -m src.main inputs/example_quiz.yaml --proposal P001 --no-preview
```

**检查点**：
- `creative_proposals.yaml` 中 3 套方案里至少 1 套的玩法描述是“多题选择 → 出人格/命格/类型结果”
- `playable_config.json` 存在
- `playable_config.json` 中 `template_id = "TPL_QUIZ_HTML"`
- 不再出现“命理翻牌被误判成 TPL_TAP”的历史回归

**补充说明**：
- 这次问题的真正根因不在 `spec_agent`，而在 `creative_agent` 没产出真正的“多题选择 → 结果”形态
- 因此回归时要**先看 `creative_proposals.yaml`，再看 `playable_config.json`**
- 对应决策记录：`docs/decisions/2026-04-22-quiz-template-routing-fix.md`
