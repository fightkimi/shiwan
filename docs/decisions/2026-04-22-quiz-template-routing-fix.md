# 测评类 brief 的模板路由修正（2026-04-22）

## 背景

Stage B2 落地 `TPL_QUIZ_HTML` 模板后，跑首次完整端到端（`inputs/example_quiz.yaml` 命理测评 brief）暴露一个问题：

**现象**：spec_agent 给测评类 brief 选了 `TPL_TAP`（或 TPL_DRAW），不会自动选 `TPL_QUIZ_HTML`。

## 根因

**真正的锅不在 spec_agent，在 creative_agent。**

第一次调试时我以为是 spec_agent 的模板枚举规则不够强，给它加了"优先级 0 特判"和"命理翻牌≠TPL_TAP"的警告。重跑——**依然选 TPL_TAP**。

看 creative_agent 实际产出才发现：对命理玄学 brief，它产出的 3 套方案全是**擦除揭秘 / 翻牌抽签 / 拖八卦盘**这类**单段交互**，根本没有"多题选择→出人格/命格"形态。spec_agent 按规则选 TPL_TAP 其实没错——玩法本身就不是测评。

换句话说：**下游 spec_agent 再严也救不了上游 creative_agent 的形态盲区。**

## 决策

两处 prompt 同时改：

### 1. `prompts/creative_director.md`（主要修正）

在 "反锚定" 条目之后插入第 11 条"测评互动类特判"：

- **触发条件**：`category` ∈ {工具, 社交, 内容} 且 `sub_category` / `core_gameplay_tags` / `references` 含测评/命理/MBTI/星座/塔罗/人格/占卜/恋爱测试等关键词
- **硬性要求**：3 套方案中**至少 1 套必须是"测评互动"形态**（多题选择→出人格/命格/类型结果），对应 case_017 / case_018 / case_019
- **反例显式拒绝**：擦除揭秘、翻牌抽签、拖八卦盘这些都不算测评，不要当成测评去做
- **留差异性**：不要 3 套全做测评

### 2. `prompts/spec_writer.md`（防御性兜底）

即使 creative_agent 漏了，spec_agent 也应尽量挽救：

- `template_id` 规则改为"按优先级顺序判断，命中即停"
- **优先级 0 特判**：测评类 brief + 多题选择玩法 → 强制 `TPL_QUIZ_HTML`
- 显式警告"命理翻牌≠TPL_TAP"：只有连续点击产生爽感/连击/消除时才是 TPL_TAP
- `size_budget` 规则加例外：`TPL_QUIZ_HTML` 上限 1024 KB，无 3D/粒子/BGM

## 验证

修完重跑 `python -m src.main inputs/example_quiz.yaml --proposal P001 --no-preview`：

- `playable_config.json` 的 `template_id = TPL_QUIZ_HTML` ✅
- `python -m src.build` 自动跑通，产物 14.8 KB
- LLM 生成 6 题 6 命格（凤栖梧桐 / 天医临凡 / 太阴命格 / 灵泉仙子 / 玄武归海 / 金元神兽）
- 总成本 ~$0.023/run

## 可复用经验

**"下游抗锅"是幻觉**。当 pipeline 某一环的输出形态错了，后面所有环节都在错误形态上做局部优化，不可能靠下游规则反推回正确形态。

排查 pipeline 问题时，**先看最上游产物**（这次是 `creative_proposals.yaml`），不要从最下游现象（template_id 选错）倒着猜。

## 遗留风险

- creative_agent 的 prompt 越加越长（当前 ~260 行），后续如果再加几个模板的特判，prompt 会开始彼此干扰。可能的下一步：把"特判规则"从单一 prompt 拆出来，按 category 动态组装 prompt
- 目前只覆盖了测评类。未来模板 `TPL_DRAG` / `TPL_SWIPE` 等如果也需要特判，要用一致的"触发条件 + 硬性要求 + 反例"三段式写，保持可读
