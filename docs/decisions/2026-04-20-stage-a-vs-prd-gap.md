# 阶段 A 现状 vs PlayMaker PRD v1.0 差距分析

- 日期：2026-04-20
- 背景：PRD v1.0（`docs/prds/2026-04-18-playmaker-v1.md`）发布，需确认当前 MVP（阶段 A 模块 ①②）的完成度和差距，作为启动阶段 B 的依据
- 参与：PM（Edithat）+ Claude Code
- 结论：**阶段 A 名义完成，实际有 2 处硬缺口会阻塞阶段 B，需先补齐尾巴再进入阶段 B**

---

## 一、模块级比对

### 模块 ① 创意生成 — 基本完成，字段需对齐

| PRD 要求 | 现状 | 差距等级 |
|---|---|---|
| 产品画像 Schema（PRD 5.3） | `inputs/example_slg.yaml` 存在但字段命名不一致 | 🟡 软缺口 |
| 案例库 20-50 个 | `cases_library.yaml` 16 个 | 🟡 软缺口 |
| 3-5 套创意方案输出 | 固定 3 套 | 🟡 软缺口 |
| 情绪曲线 / 钩子 / 失败 / CTA | 都有 | ✅ |
| 风格偏好 + 包体档位 两个枚举输入 | 风格是字符串，包体是数字 | 🟡 软缺口 |

**产品画像字段 mismatch 细节**：

| PRD 字段 | 现有字段 | 处理 |
|---|---|---|
| `emotion_tone` | `emotion_selling_points` | 需重命名 |
| `size_tier: standard_5mb \| premium_8mb` | `package_size_limit_mb: 5` + `allow_premium_size: true` | 需改枚举 |
| `style_preference` (Enum) | `art_style_preference` (字符串) | 需枚举化 |
| `prohibited_elements` | `forbidden_elements` | 需重命名 |
| `target_audience.tags` | `target_audience.player_mindset_tags` | 需重命名 |
| `brand_colors` | 无 | 需新增（可选字段）|
| `additional_notes` | `notes` | 需重命名 |

### 模块 ② 玩法逻辑 — Part A 完成，Part B/C 完全缺失

| PRD 要求 | 现状 | 差距等级 |
|---|---|---|
| Part A：`playable_spec.md` 逻辑规格文档 | 已有 14 节 PM 交付版，甚至超出 PRD | ✅ |
| Part B：`playable_config.json` 结构化配置 | **无** | 🔴 硬缺口 |
| Part C：`demo_script.json` 演示脚本 | **无** | 🔴 硬缺口（但 PRD 6.4 说在"玩法稳定后"即 QA 通过后生成，可延后到模块 ④）|
| 可玩模板库（5 个起步） | `config/templates.yaml` 仅 22 行占位元数据，无 Phaser 代码 | 🔴 硬缺口（这就是阶段 B 的第 1 周任务）|
| 选定模板 ID + 状态机 + slot 规格 | 当前 spec 为自由描述，未锚定到模板接口 | 🔴 和模板系统未打通 |

### 模块 ③ 素材处理 — 未启动（符合阶段 A 预期）

| PRD 要求 | 现状 |
|---|---|
| 美术风格包（参考图 + 配色 + AIGC prompt 模板 + 后处理配置） | `style_packs.yaml` 仅 11 行占位 |
| Flux / SD API 接入 | 无 |
| 抠图/压缩/格式转换流水线 | 无 |

### 模块 ④ 代码生成 — 未启动（符合阶段 A 预期）

- PRD 选型 **Phaser 3**，当前项目无任何前端代码
- 现有 `preview.html` 是"展示预览页"（给 PM 看方案的可视化卡片），和 PRD 定义的"可玩切片"是完全不同的东西，不要混淆

### 模块 ⑤⑥ — P2 远期，当前不做

---

## 二、工程规范层面的缺口

| CLAUDE.md 规定 | 现状 | 本次已修复 |
|---|---|---|
| `docs/` 目录承载 prds / specs / plans / tests / decisions | 原先不存在 | ✅ 本次建立 |
| PRD 入库到 `docs/prds/` | PRD 在桌面未入库 | ✅ 本次归档 |
| 大任务用 `task-execute` + `claude-progress.md` | 未建立 | ⏳ 阶段 B 启动时建 |
| 验证脚本沉淀到 `docs/tests/` | smoke test 存在但未文档化 | ⏳ 后续补 |

---

## 三、决策：启动阶段 B 前的补齐清单

在进入阶段 B 的 Phaser 模板开发之前，先补齐以下"A 阶段尾巴"：

| # | 任务 | 产出 | 优先级 |
|---|---|---|---|
| 1 | 建立 `docs/` 目录结构 + PRD 入库 | `docs/prds/2026-04-18-playmaker-v1.md` | P0（本次完成）|
| 2 | 归档本次差距分析 | 本文档 | P0（本次完成）|
| 3 | 补 `playable_config.json` 产出 | 改造 `src/spec_agent.py`，多产出一份结构化配置 | P0 |
| 4 | 产品画像 Schema 对齐 PRD 5.3 | 新 example + 兼容旧字段的 loader | P0 |
| 5 | （可延后）案例库从 16 扩到 20+ | — | P1 |
| 6 | （可延后）`demo_script.json` | PRD 6.4 允许延后到模块 ④ 阶段 | P2 |

## 四、遗留决策（待定）

1. `playable_config.json` 的生成方式：
   - 方案 A：spec Agent 多吐一段 JSON（一次调用）→ 简单但耦合
   - 方案 B：新增轻量提取 Agent（两次调用）→ 干净但慢一倍
   - **倾向方案 A**，后续必要时再拆
2. 阶段 B 第 1 周模板选择：PRD 建议 5 个模板起步，但 CLAUDE.md 要求 MVP 驱动，**先只做 TPL_TAP 一个跑通**，验证参数化接口可行后再扩
3. AIGC 选型实测对比留到阶段 B 第 2 周开始前再做

---

## 五、本次差距分析的经验教训

- **教训 1**：MVP v0.1 开发时没有完整 PRD 做锚点，字段命名全凭当时直觉，现在要回头对齐。下次任何阶段启动前必须先有 PRD 入库
- **教训 2**：`playable_config.json` 这种"机器可读输出"在 MVP 阶段被忽略了，只做了 PM 可读的 Markdown。结构化输出是系统集成的硬需求，不能再忽略
- **教训 3**：`docs/` 目录从项目第一天就该建起来，不能等到遇到问题再补
