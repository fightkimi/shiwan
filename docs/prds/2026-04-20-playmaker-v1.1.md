# 试玩广告 Agent 工具 · 产品需求文档 (PRD)

> 产品名称：PlayMaker（暂定）
> 版本：**v1.1 架构更新版**
> 作者：Edithat
> 日期：2026-04-20
> 所属平台：GuangWorkflow 场景化 Agent 工具
> 状态：待评审
> 前版：`docs/prds/2026-04-18-playmaker-v1.md`（v1.0 内部讨论稿）

---

## 版本更新说明（v1.0 → v1.1）

本版本基于 2026-04-20 的架构讨论，对 v1.0 做了以下结构性更新：

| 变更模块 | 原 v1.0 做法 | v1.1 新做法 | 决策依据 |
|---|---|---|---|
| **模块 ③ 素材处理** | AI 全生成（Flux / SD） | **三路并行**：AI 生成 2D + **用户上传/集成 3D 正式资源** + 预置素材库 | 游戏厂商已有大量 3D 资产，"编排复用"比"从零生成"更符合真实工作流 |
| **模块 ④ 代码生成** | 单一 Phaser 3 引擎 | **双轨引擎**：Phaser 3（2D） + **PlayCanvas（3D）** | 试玩广告市场 3D 表现力不可或缺，PRD v1.0 对 3D 的覆盖不足 |
| **模块 ④ 代码生成架构** | 隐式的"全 Agent" | **分层混合**：确定性工作用 Python 脚本 + LLM 只在"逻辑定制 / QA 修复"两个节点介入 | 避免把模板加载、资产内联这类确定性工作交给 LLM 的反模式 |
| **LLM 选型** | 隐式绑定单一 Provider | **多 Provider 抽象 + Agent 绑定配置**：支持 MiniMax / Kimi / Doubao / Claude 切换，默认 MiniMax | 锁定单一模型厂商是 MVP 期大忌；代码生成可按需切换高质量 Provider |
| **包体档位** | standard_5mb / premium_8mb | 新增 **ultra_10mb**（3D 品质档，AppLovin / Unity Ads 支持） | 3D 资产对包体需求更高 |

v1.0 中的定位、用户、价值主张、模块 ①②⑤⑥ 的设计保持不变。

---

## 一、文档定位与阅读指南

这份 PRD 覆盖试玩广告 Agent 工具的**完整产品设计**，包含六大核心模块。它服务三个目的：

1. **对内对齐**：让所有相关方（你自己、未来的开发伙伴、团队负责人）对"这个产品到底要做什么"形成一致理解
2. **开发指导**：每个模块都写到可以指导 Claude Code 开发的颗粒度
3. **决策记录**：每一个设计决策都写明了"为什么这样做"和"不这样做的替代方案"

**阅读建议**：
- 如果你只有 10 分钟：读第二章（产品定位）和第三章（核心概念）
- 如果你要评审完整产品：按顺序读完前十章
- 如果你要开始开发某个模块：跳到对应章节，每个模块都有独立的输入输出定义和验收标准
- 如果你想快速看 v1.1 新增了什么：读开头的"版本更新说明" + 第七章、第八章、第十一章

**重要提示**：六个模块按**优先级分层**，不是平均用力：
- P0（核心）：模块 ① 创意生成 + 模块 ② 玩法逻辑 — 已有 MVP v0.1 基础，写得最详细
- P1（重要）：模块 ③ 素材处理 + 模块 ④ 代码生成 — 写到可指导开发的程度
- P2（远期）：模块 ⑤ 平台接入 + 模块 ⑥ 数据闭环 — 方向性设计，预留接口

---

## 二、产品定位

### 2.1 一句话定义

**PlayMaker** 是一个 AI Agent 驱动的试玩广告（Playable Ads）端到端生产工具，输入游戏产品画像 + 可选的已有资产库，输出可直接投放的 H5 可玩切片和贴片视频。

### 2.2 解决的核心问题

试玩广告是当前游戏买量投放中转化率最高的创意形式。但它的生产链路**极其重**：

| 环节 | 传统做法 | 痛点 |
|---|---|---|
| 创意策划 | 2-3 个资深创意策划头脑风暴 | 创意同质化严重，好创意极度稀缺 |
| 玩法设计 | 策划出设计文档，反复评审 | 周期长（3-5 天），修改成本高 |
| 美术生成 | 美术团队按规格绘制 / 3D 建模师建资产 | 外包成本高，风格一致性难保证；**已有游戏资产难以复用到广告** |
| 代码开发 | 前端开发写 H5 游戏 | 开发周期 5-10 天，占技术团队产能 |
| 素材压缩 | 手动优化，反复测试 | 包体控制是试错过程 |
| 投放对接 | 手动上传到各平台 | 多平台规格不同，重复劳动 |
| 数据优化 | 人工分析，经验驱动 | 反馈滞后，优化方向靠猜 |

**一个试玩广告的生产周期通常是 2-4 周，成本几万到几十万，而广告的有效生命周期可能只有几周。**

PlayMaker 的目标是把这条链路的边际成本降低 80% 以上，把生产周期从周级压缩到天级甚至小时级。

### 2.3 目标用户

**首要目标**：中大型游戏厂商的买量团队、发行团队、美术资产团队

典型代表：莉莉丝、叠纸、鹰角、米哈游、4399、星合互娱

用户画像：
- **买量操盘手 / 创意总监**：每月需要产出 10-50 套试玩广告素材，对 CTR 和 IPM 高度敏感，预算充足但创意产能不足
- **美术 TA / 资产管理员**（v1.1 新增的用户画像）：管理游戏已有的 3D 模型、动画、特效库，希望能快速把这些资产变成多套广告素材

**次要目标**：专业做买量投放的第三方代理公司、出海发行商

**长期目标**：SaaS 化，任何规模的游戏团队均可付费使用

### 2.4 核心价值主张

1. **创意不再是瓶颈**：AI 生成的创意方案数量无限、方向多元、迭代速度极快
2. **从创意到可玩一步到位**：不需要在策划、美术、开发之间反复传递，Agent 链路端到端打通
3. **已有资产高效复用**（v1.1 重点）：游戏项目里已建好的 3D 角色、场景、特效、动画，通过资产库接入后可在多个广告中编排复用，避免重复建模
4. **包体天然可控**：预算约束从创意阶段就介入，不再是最后一步的惊吓
5. **数据驱动迭代**：投放数据反哺创意 Agent，越用越好
6. **LLM 选型自由**（v1.1 新增）：不锁定单一模型厂商，MiniMax / Kimi / Doubao / Claude 等可按任务切换

### 2.5 关键认知（产品团队必须内化的）

**认知 1：试玩广告的创意和被投游戏的玩法无关**

一个 SLG 的广告可以是"救小人"，一个放置游戏的广告可以是"拔栓扔雷"。创意和原游戏之间只需要**情绪调性**的关联（策略感、爽快感、治愈感等），不需要玩法的关联。

**认知 2：AI 擅长 2D 生成，不擅长 3D 生成**（v1.1 新增）

当前 AI 的能力边界：
- **2D 图像生成**成熟（Flux / SD / Midjourney 可用于生产）
- **3D 模型生成**（Meshy / Tripo / Rodin）质量不稳定，骨骼绑定和动画基本没法自动化
- **粒子特效 / Shader**几乎无法生成

所以 PlayMaker 的正确姿势是：
- **2D 资产** → AI 生成为主
- **3D 资产** → 接用户已有资产（游戏项目里的 glb / 动画 / 特效） + 未来必要时引入"3D→2D 烘焙"补位
- **代码** → 分层：模板骨架人工预写，LLM 只做"slot 填充 + 细节定制"，不做"从零生成引擎代码"

**认知 3：创意和原游戏之间决定整个产品的架构**

我们不是在"把游戏变小"，而是在"创造一个全新的 60 秒爽感体验"。但这个体验可以**用游戏已有的美术资产去承载**——这是 v1.1 相对 v1.0 最重要的认知升级。

### 2.6 交付物定义

PlayMaker 的核心交付物是**两件套**：

1. **H5 可玩切片**：单文件 HTML，在手机浏览器里可以直接玩 60 秒
   - 2D 档：standard（≤5MB）/ premium（≤8MB），Phaser 3 引擎
   - 3D 档：compact（≤8MB）/ ultra（≤10MB），PlayCanvas 引擎
2. **贴片视频**：由可玩切片自动录屏生成，6s / 15s / 30s 多时长版本，和切片内容强关联

两件套的关系是**切片为本体，视频为衍生物**。视频就是"一个理想玩家在玩这个切片"的录屏，用户在 YouTube 看到的视频画面，点进去后就能真的玩到。

---

## 三、核心概念与术语

在 PRD 后续章节中会反复使用以下术语，统一定义：

| 术语 | 定义 |
|---|---|
| 产品画像 (Product Brief) | 被投放游戏的结构化描述：品类、人群、情绪卖点、转化目标等 |
| 创意方案 (Creative Proposal) | Agent 生成的试玩广告创意方向，包含玩法、钩子、情绪曲线、CTA 等 |
| 可玩模板 (Playable Template) | 参数化的 H5 游戏骨架，暴露标准接口供 Agent 填充，按引擎分 2D/3D 家族 |
| 玩法套路 (Gameplay Pattern) | 经过验证的试玩广告交互范式，如"拖拽放置"、"一键点击"、"划线引导" |
| 美术风格包 (Style Pack) | 一组预设的美术风格约束，包含参考图、AIGC prompt 模板、配色方案（仅 2D AI 生成路径使用） |
| **资产库 (Assets Library)** | v1.1 新增。用户已有的 3D/2D 资产集合，含 manifest.yaml 清单，可被创意和 spec Agent 感知并编排复用 |
| **资产清单 (Asset Manifest)** | v1.1 新增。`assets_library/manifest.yaml`，声明每个资产的类型、路径、描述、动画、包体等元数据 |
| **资产来源标签 (Asset Source)** | v1.1 新增。每个资产在 spec 中标注来源：`reuse`（复用已有）/ `generate`（AI 生成）/ `preset`（预置素材库）|
| 核心爽点 (Core Hook) | 试玩广告前 3-5 秒抓住用户注意力的设计 |
| 情绪曲线 (Emotion Curve) | 60 秒体验中的情绪起伏设计：紧张→决策→爽感→悬念 |
| 包体预算 (Size Budget) | 对 H5 文件总大小的约束分配：代码/图像/音频/字体/3D 模型/动画/缓冲 |
| 演示脚本 (Demo Script) | 录屏时使用的程序化操作脚本，模拟"理想玩家"的行为 |
| CTA (Call To Action) | 试玩结束后的行动号召，引导用户下载真实游戏 |
| CTR (Click-Through Rate) | 点击率，衡量贴片视频吸引力的核心指标 |
| IPM (Installs Per Mille) | 每千次展示的安装量，衡量整条漏斗效率的终极指标 |
| MRAID (Mobile Rich Media Ad Interface) | IAB 定义的移动端富媒体广告技术规范 |
| 案例灵感库 (Cases Library) | 结构化的爆款试玩广告案例集合，为创意 Agent 提供参考范式 |
| **LLM Provider** | v1.1 新增。LLM 服务提供方抽象层，支持 MiniMax / Kimi / Doubao / Claude 等可配置切换 |
| **Agent 绑定 (Agent Binding)** | v1.1 新增。每个 Agent 任务（creative / spec / code / qa）到 LLM Provider 的映射配置 |

---

## 四、系统架构总览

### 4.1 六大模块与数据流

```
┌──────────────────────────────────────────────────────────────────────────┐
│                                                                          │
│   产品画像     案例灵感库     美术风格包     可玩模板库    【资产库】    │
│      │             │              │              │           │          │
│      └──────┬──────┘              │              │           │ (v1.1)   │
│             ▼                     │              │           │          │
│  ┌──────────────────────┐         │              │           │          │
│  │ ① 创意生成 Agent     │◄────────┼──────────────┼───────────┘          │
│  │   感知可用资产，      │         │              │                      │
│  │   生成 3-5 套方案    │         │              │                      │
│  └──────────┬───────────┘         │              │                      │
│             │ 人工选定             │              │                      │
│             ▼                     │              │                      │
│  ┌──────────────────────┐         │              │                      │
│  │ ② 玩法逻辑 Agent     │         │              │                      │
│  │   选定模板 + 配置    │         │              │                      │
│  │   + 资产来源标注     │         │              │                      │
│  │   + 演示脚本         │         │              │                      │
│  └──────────┬───────────┘         │              │                      │
│             │                     │              │                      │
│        ┌────┴────┐                │              │                      │
│        ▼         ▼                ▼              ▼                      │
│  ┌──────────────────────┐ ┌──────────────────────────┐                 │
│  │ ③ 素材处理 Agent      │ │ ④ 代码生成 Pipeline       │                 │
│  │   三路分发：          │ │   2D / 3D 双轨            │                 │
│  │   · AI 生成 2D        │ │   · 确定性脚本 80%        │                 │
│  │   · 用户资产复用      │ │   · LLM 定制 20%          │                 │
│  │   · 预置素材库        │ │   · 多 Provider 可选       │                 │
│  └──────┬───────────────┘ └──────────┬──────────────┘                   │
│         │                            │                                  │
│         └──────────────┬─────────────┘                                  │
│                        ▼                                                │
│               ┌──────────────────┐                                      │
│               │   自动 QA Agent   │                                     │
│               │   帧率/包体/触控  │                                     │
│               └────────┬─────────┘                                      │
│                        │ 人工评审                                        │
│                        ▼                                                │
│               ┌──────────────────┐                                      │
│               │ 两件套交付        │                                     │
│               │ H5 切片 + 视频   │                                      │
│               └────────┬─────────┘                                      │
│                        │                                                │
│              ┌─────────┴──────────┐                                     │
│              ▼                    ▼                                     │
│        ┌───────────┐    ┌──────────────┐                                │
│        │ ⑤ 平台接入 │    │ ⑥ 数据闭环    │                               │
│        │   投放 API │    │   反馈→创意   │                               │
│        └───────────┘    └──────────────┘                                │
│                                                                         │
│    ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─    │
│    包体预算（2D 5/8MB · 3D 8/10MB）全流程贯穿约束                         │
└──────────────────────────────────────────────────────────────────────────┘
```

### 4.2 模块间依赖关系

| 模块 | 前置依赖 | 输出给 |
|---|---|---|
| ① 创意生成 | 产品画像 + 案例灵感库 + **可用资产清单**（v1.1） | ② 玩法逻辑 |
| ② 玩法逻辑 | ① 的选定方案 + 可玩模板库（2D/3D） | ③ 素材处理、④ 代码生成 |
| ③ 素材处理 | ② 的美术资产清单（含来源标签）+ 美术风格包 + **用户资产库** | ④ 代码生成 |
| ④ 代码生成 | ② 的逻辑 Schema + ③ 的素材 + 可玩模板（按引擎分轨） | 自动 QA → 交付 |
| ⑤ 平台接入 | 交付物（H5 + 视频） | ⑥ 数据闭环 |
| ⑥ 数据闭环 | ⑤ 的投放数据 | ① 创意生成（反哺） |

### 4.3 两个人工评审点

整条链路中只有两处需要人工介入：

1. **创意方向选定**：模块 ① 产出 3-5 套方案后，由 PM / 操盘手选定一套进入后续生产
2. **Demo 实测**：模块 ④ 产出 H5 后，由 PM 在手机浏览器里实测，确认体验再进入交付

其他环节全自动。若 QA Agent 3 轮修复仍不通过，标记为"需要人工介入"，由前端 / TA 介入。

### 4.4 包体预算贯穿机制

包体预算不是某一步的 checklist，而是**全流程可见的全局状态**。每个模块在执行时都要：

1. **读取**当前包体档位（2D standard 5MB / 2D premium 8MB / 3D compact 8MB / 3D ultra 10MB）
2. **检查**本步骤即将产出的资产是否超出分配预算
3. **报告**本步骤完成后的已用预算和剩余预算
4. **拦截**超标方案（在创意阶段就过滤掉资产复杂度超标的创意）

#### 2D 标准档 5MB 预算分配

| 资源类型 | 预算 | 说明 |
|---|---|---|
| 代码（框架 + 业务） | 约 350 KB | Phaser 3 压缩后约 200KB + 业务代码 150KB |
| 图像（精灵图集 + UI） | 约 2.8 MB | 角色、场景、UI 元素 |
| 音频（BGM + 音效） | 约 800 KB | 一首 30s BGM + 10-15 个音效 |
| 字体 | 约 150 KB | 一套字体子集化 |
| 缓冲余量 | 约 900 KB | 应对意外膨胀 |

**2D 品质档 8MB**：图像扩大到 4.5MB，音频扩大到 1.5MB，其他基本不变。

#### 3D 紧凑档 8MB 预算分配（v1.1 新增）

| 资源类型 | 预算 | 说明 |
|---|---|---|
| 代码（PlayCanvas + 业务） | 约 700 KB | PlayCanvas Engine 压缩后约 500KB + 业务代码 200KB |
| 3D 模型（glb，含贴图） | 约 3.5 MB | 主角 + 2-3 个辅助物体，建议低多边形 |
| 动画剪辑 | 约 500 KB | 主角 4-5 个动画（待机/动作/结束） |
| 2D UI 贴图 | 约 800 KB | HUD、CTA、计分计时 |
| 粒子贴图 / FX | 约 600 KB | 3-5 个通用特效 |
| 音频 | 约 800 KB | BGM + 关键音效 |
| 字体 | 约 150 KB | 字体子集化 |
| 缓冲余量 | 约 950 KB | 应对意外膨胀 |

**3D 品质档 10MB**：3D 模型扩大到 5MB，FX 扩到 1MB，其他按比例增加。**仅限 AppLovin / Unity Ads 等支持大包体的平台**，Google / Meta / TikTok 不建议使用。

---

## 五、模块 ① · 创意生成

### 5.1 模块定位

**P0 核心模块**。这是整个产品最有价值、最有差异化、也是 MVP v0.1 已经验证过的部分。一个好的试玩广告 Agent 工具，核心竞争力在于"能不能持续产出新鲜的、高转化的创意"，而不是"能不能把代码写对"。

v1.1 对创意 Agent 的一个重要升级：**创意生成时必须感知用户可用的资产库**，优先生成能复用已有资产的创意，避免"创意很好但没资产做"的错配。

### 5.2 输入

| 输入项 | 来源 | 格式 | 说明 |
|---|---|---|---|
| 产品画像 | 用户填写 | YAML / JSON | 品类、人群、情绪卖点、转化目标、禁用元素等 |
| 案例灵感库 | 系统预置 + 用户自建 | YAML / JSON | 20-50 个结构化的爆款案例 |
| **资产库清单**（v1.1 新增） | 用户上传 / 项目集成 | YAML (manifest.yaml) | 用户已有的 3D/2D 资产元数据 |
| 美术风格偏好 | 用户选择 | Enum | Q 版卡通 / 像素风 / 低多边形 / 其他自定义 |
| 包体档位 | 用户选择 | Enum | standard_5mb / premium_8mb / compact_8mb_3d / ultra_10mb_3d |
| 生成数量 | 用户选择 | Integer | 3 / 5（默认 3） |

### 5.3 产品画像的字段定义

```yaml
product_brief:
  game_name: "剑与远征"                   # 游戏名称
  category: SLG                           # 主品类
  sub_category: "卡牌策略"                # 子品类
  target_audience:
    age_range: "18-35"
    gender: "男女均有"
    tags: ["策略爱好者", "放置党", "日系审美"]
  emotion_tone:                           # 情绪卖点（可多选）
    - 策略感
    - 收集欲
    - 养成满足
  conversion_goal: "下载安装"             # 转化目标
  style_preference: "Q版卡通"             # 美术风格偏好
  size_tier: "standard_5mb"               # 包体档位
  brand_colors: ["#3B82F6", "#EF4444"]    # 品牌色（可选）
  prohibited_elements:                    # 禁用元素
    - 真实暴力
    - 赌博元素
    - 宗教符号
  additional_notes: "希望突出角色收集的乐趣" # 补充说明
  assets_library: "assets_library/manifest.yaml"  # v1.1 新增，可选
```

### 5.4 案例灵感库的字段定义

（沿用现有 `config/cases_library.yaml` Schema，不展开）

### 5.5 输出

**创意方案文档** (creative_proposals.md)，包含 N 套方案，每套结构沿用 v1.0 定义。v1.1 新增字段：

```markdown
## 资产复用规划（v1.1 新增）
- 复用（reuse）：
  - CHAR_SOLDIER_01 → 用作玩家单位
  - FX_EXPLOSION_01 → 爆炸特效
- AI 生成 2D（generate_2d）：
  - UI 倒计时条
  - CTA 按钮
- AI 生成 3D（generate_3d）：（一般留空；若必须新建，列出来让 PM 知道）
- 预置素材（preset）：
  - SFX_BUTTON_TAP（通用按钮音效）
- 缺失（missing）：（如有无法满足的资产需求，列出来让 PM 决定是否补建）
```

### 5.6 Agent Prompt 设计要点

创意 Agent 的 system prompt 必须包含以下关键指令：

1. **角色设定**：资深试玩广告创意策划，深刻理解"创意和原游戏无关"的本质
2. **双层创意机制**：
   - 套路层：从案例库中检索匹配的成熟范式
   - 创新层：基于套路做变体和跨品类组合
3. **资产感知**（v1.1）：生成创意时优先考虑 assets_library 里已有的资产，把"资产复用率"作为评分维度之一
4. **硬性约束**：方案之间玩法必须不同、必须引用案例、包体必须在预算内
5. **质量要求**：描述必须具体有画面感、情绪曲线必须有起伏、CTA 必须有策略

### 5.7 质量评估维度

| 维度 | 评估标准 | 权重 |
|---|---|---|
| 新鲜度 | 方案是否有让人眼前一亮的元素，而非套路堆砌 | 25% |
| 可执行性 | 分秒级描述是否足够具体，美术和开发能否直接动手 | 20% |
| 情绪设计 | 情绪曲线是否有明确的起伏，钩子和失败设计是否巧妙 | 20% |
| 差异化 | 3 套方案之间是否有真实的策略差异，而非换皮 | 15% |
| **资产适配**（v1.1 新增） | 方案需要的资产在 assets_library 里的覆盖率 | 20% |

### 5.8 未来演进：从 few-shot 到 RAG

MVP v0.1 使用的是 few-shot 方式（案例库全量嵌入 prompt）。当案例库超过 50 个或品类覆盖超过 10 个时，需要升级为 RAG 检索方式：

1. 案例库转为向量数据库存储（建议用 ChromaDB 或 Pinecone）
2. 输入产品画像后，先检索 Top-K 最相关的案例
3. 只把相关案例注入 prompt，减少 token 消耗和注意力分散

---

## 六、模块 ② · 玩法逻辑

### 6.1 模块定位

**P0 核心模块**。把选定的创意方案转化为可执行的程序逻辑，是从"创意文档"到"真实游戏"的桥梁。MVP v0.1 中的"设计文档 Agent"是这个模块的前身，完整版需要输出更结构化、更精确的技术规格。

### 6.2 输入

| 输入项 | 来源 | 格式 |
|---|---|---|
| 选定的创意方案 | 模块 ① 的输出 | Markdown |
| 可玩模板清单 | 系统预置（2D/3D 双轨） | YAML |
| 资产库清单（v1.1） | 用户上传 | manifest.yaml |
| 包体档位 | 用户在模块 ① 中选定 | Enum |

### 6.3 可玩模板库设计（v1.1 扩展为双轨）

可玩模板按**引擎**和**交互模式**两个维度组成矩阵：

#### 2D 模板家族（Phaser 3 为主，6 个）

| 模板 ID | 名称 | 操作方式 | 典型用途 | 引擎 | 技术复杂度 |
|---|---|---|---|---|---|
| TPL_TAP_2D | 一键点击 | 点击 / 长按 | 点击射击、点击合成、Tap to reveal | Phaser 3 | 低 |
| TPL_DRAG_2D | 拖拽放置 | 拖拽 | 拔栓扔雷、拖拽合成、分类放置 | Phaser 3 | 中 |
| TPL_SWIPE_2D | 滑动切换 | 上下左右滑 | 闪避障碍、滑动消除、方向选择 | Phaser 3 | 中 |
| TPL_DRAW_2D | 划线引导 | 手指画线 | 画线救人、路径引导、连线消除 | Phaser 3 | 高 |
| TPL_CHOICE_2D | 选择分支 | 点选选项 | 二选一、错误引导、策略选择 | Phaser 3 | 低 |
| TPL_QUIZ_HTML（v1.1 新增） | 问答测评 | 连续 N 题点选 + 结果页 | MBTI/星座/命理/恋爱人格/前世测试 | 纯 HTML/CSS | 极低 |

**TPL_QUIZ_HTML 说明（v1.1 新增）**：面向"对话互动 / 人格测试 / 命理玄学"这条独立爆款赛道——结构上是 5-15 题累计打分，最终产出一张可截图分享的结果页（人格标签 / 命格 / 守护神等）+ CTA。关键特征：
- **纯 HTML/CSS 实现**，不依赖 Phaser 引擎，包体可压到 ≤1MB（是所有模板里成本最低的一档）
- 对 LLM 的需求只有 L1（题目 / 选项 / 结果文案全部文本生成），MiniMax 足够
- 结果页设计为"可截图分享"——测试类广告天然具备二次传播属性，这是它不同于其他模板的核心价值

#### 3D 模板家族（PlayCanvas，起步 3 个；v1.1 新增）

| 模板 ID | 名称 | 操作方式 | 典型用途 | 开发优先级 |
|---|---|---|---|---|
| TPL_TAP_3D | 3D 点击 | 点击 3D 物体 | 点击敌人射击、点击建筑升级、点击开箱 | 阶段 B 第一优先 |
| TPL_DRAG_3D | 3D 拖拽 | 拖拽 3D 物体到目标区 | 拖兵到战场、拖建筑到地块、拖物资救援 | 阶段 B 第二优先 |
| TPL_CHOICE_3D | 3D 分支选择 | 点选 3D 场景中的选项 | 策略选择、路线选择 | 阶段 B 第三优先 |

**为什么 3D 只做 3 个**：3D 模板开发成本是 2D 的 3-5 倍（场景、光照、相机、后处理都要预写），MVP 阶段先覆盖最常用的三个交互模式，SWIPE 和 DRAW 在 3D 下使用频次低、复杂度高，延后到阶段 C。

#### 模板的标准接口定义

每个模板（不论 2D/3D）都暴露统一的标准接口，区别只在资产类型和渲染后端：

```yaml
template:
  id: TPL_DRAG_3D
  engine: playcanvas              # v1.1 新增字段
  name: "3D 拖拽放置"
  
  # 场景层结构
  layers:
    - scene_3d: "3D 主场景（含相机、灯光、后处理）"
    - game_objects_3d: "可交互的 3D 物体层"
    - ui_2d: "HUD UI 层（2D 覆盖在 3D 上方）"
    - cta: "CTA 层（结束时浮出）"
  
  # 可配置参数
  params:
    duration_seconds: 60
    drag_objects_count: 3
    target_zones_count: 3
    success_threshold: 2
    fail_design: "near_miss"
    difficulty_curve: "easy_hard_easy"
    camera_preset: "tilted_top_down"  # 3D 专属
    lighting_preset: "warm_outdoor"   # 3D 专属
  
  # Agent 需要填充的 slot
  slots:
    env_skybox: "场景天空盒"
    ground_material: "地面材质"
    drag_objects:              # 每个拖拽物体指向 assets_library 里的资产 ID
      - asset_ref: "CHAR_SOLDIER_01"
        animations_used: [idle, run, attack]
      - asset_ref: "CHAR_SOLDIER_02"
    target_zones_3d: "目标区域的 3D 标记（模型 or 粒子）"
    success_fx: "FX_EXPLOSION_01"   # 引用预置或已有特效
    bgm: "BGM 文件"
    sfx_drag / sfx_drop / sfx_fail: "音效 ID"
    cta_text / cta_style: "CTA 配置"
```

### 6.4 输出

模块 ② 的输出包含三个部分：

**Part A：逻辑规格文档** (playable_spec.md)

沿用 v0.1 的设计文档 Agent 输出格式，v1.1 强化以下字段：
- 选定的模板 ID 及 `engine`（2d/3d）
- 每个资产明确标注 `asset_source`：`reuse` / `generate_2d` / `generate_3d` / `preset`
- 每个资产引用 `asset_ref`（指向 assets_library 里的 ID）或 `description`（需 AI 生成时的描述）
- 状态机、事件 Schema、数值表（沿用）

**Part B：结构化配置** (playable_config.json)

v0.1 已交付的机器可读配置，v1.1 扩展字段：

```json
{
  "template_id": "TPL_DRAG_3D",
  "engine": "playcanvas",
  "params": { "duration_seconds": 60, "camera_preset": "tilted_top_down", ... },
  "slots": {
    "drag_objects": [
      { "asset_ref": "CHAR_SOLDIER_01", "source": "reuse", "animations_used": ["idle", "run", "attack"] },
      { "asset_ref": "CHAR_SOLDIER_02", "source": "reuse", "animations_used": ["idle", "run"] }
    ],
    "success_fx": { "asset_ref": "FX_EXPLOSION_01", "source": "preset" },
    "cta": { "text": "立即下载", "style": {...} }
  },
  "size_budget": {
    "tier": "compact_8mb_3d",
    "code_kb": 700,
    "model_kb": 3500,
    "animation_kb": 500,
    "ui_kb": 800,
    "fx_kb": 600,
    "audio_kb": 800,
    "font_kb": 150,
    "buffer_kb": 950
  }
}
```

**Part C：演示脚本** (demo_script.json)

在模块 ④ 的 QA 通过后生成，描述"理想玩家"如何操作切片，用于录屏。

### 6.5 验收标准

- 逻辑规格文档 ≥ 2500 字，覆盖所有必需章节
- playable_config.json 可被模块 ④ 直接解析使用
- 选定的模板存在于模板库中
- **所有资产引用的 `asset_ref` 必须在 assets_library 或预置素材库中存在**（v1.1 硬约束）
- 所有 slot 的规格定义完整（尺寸、格式、数量）
- 包体预估 ≤ 选定档位

---

## 七、模块 ③ · 素材处理（v1.1 重写）

### 7.1 模块定位

**P1 重要模块**。把模块 ② 输出的资产清单转化为真实的图像、3D 模型、音频、字体文件。

**v1.1 核心变化**：从"AI 全生成"转向"三路分发"——编排复用优先于从零生成。这是基于"游戏厂商已有大量 3D 资产"这一真实情况做的定位调整。

### 7.2 输入

| 输入项 | 来源 | 格式 |
|---|---|---|
| 资产清单 | 模块 ② 的 playable_config.json | JSON |
| 用户资产库 | 用户上传 | `assets_library/` 目录 + manifest.yaml |
| 预置素材库 | 系统预置 | `presets/` 目录 |
| 美术风格包 | 系统预置（仅 2D AI 生成路径用） | YAML + 参考图 |
| 包体预算分配 | 模块 ② 的 size_budget | JSON |

### 7.3 资产三路分发（v1.1 核心设计）

每个资产根据 Part B 中的 `source` 字段走不同路径：

```
           playable_config.json 的 slots 字段
                      │
       ┌──────────────┼──────────────┐
       ▼              ▼              ▼
   source:        source:        source:
   reuse          generate_2d    preset
   (用户资产库)    (AI 生成)       (预置素材库)
       │              │              │
       ▼              ▼              ▼
  ┌─────────┐   ┌──────────┐   ┌──────────┐
  │ 读取     │   │ Flux/SD  │   │ 按 ID    │
  │ manifest │   │ 生成      │   │ 查表     │
  │ 拷贝文件 │   │  ↓       │   │ 拷贝     │
  │  ↓      │   │ 后处理    │   └────┬─────┘
  │ 格式校验 │   │ (抠图/   │        │
  │ & 压缩  │   │ 压缩/    │        │
  └────┬────┘   │ 格式转换) │        │
       │        └─────┬────┘        │
       │              │              │
       └──────────────┼──────────────┘
                      ▼
               ┌─────────────┐
               │ 资产合规校验 │
               │ 风格一致性   │ (仅 AI 生成走)
               │ 包体预算检查 │
               └──────┬──────┘
                      ▼
               打包 assets/ 目录
```

### 7.4 用户资产库（assets_library）

#### 7.4.1 目录结构

```
项目根目录/
└── assets_library/
    ├── manifest.yaml                   # 资产元数据清单
    ├── models/                         # 3D 模型（推荐 glb 格式）
    │   ├── soldier_01.glb
    │   ├── building_base_01.glb
    │   └── tank_01.glb
    ├── textures/                       # 独立贴图（如模型已内嵌则不需要）
    │   └── ground_grass_01.png
    ├── animations/                     # 独立动画片段（可选，一般内嵌在 glb 中）
    ├── fx/                             # 粒子特效描述（PlayCanvas JSON 格式）
    │   └── explosion_01.json
    ├── images_2d/                      # 用户已有的 2D 素材
    │   └── logo_brand.png
    ├── audio/                          # 用户已有的音频
    │   ├── bgm_march.mp3
    │   └── sfx_explosion.mp3
    └── fonts/
        └── brand_font.woff2
```

#### 7.4.2 manifest.yaml Schema

```yaml
# 版本标记，未来扩展兼容用
manifest_version: "1.0"

# 资产分类列表
assets:
  # 3D 角色
  - id: CHAR_SOLDIER_01
    type: 3d_character
    file: models/soldier_01.glb
    description: "Modern infantry soldier, full combat gear, realistic"
    animations: [idle, run, shoot, die]
    polycount: 8500                    # 面数，用于品质档位筛选
    bbox: [1.0, 1.8, 0.5]              # 包围盒尺寸，用于场景布局
    size_kb: 640
    rights: "company_owned"            # 版权归属：company_owned / licensed / free
    tags: [military, realistic, human]
  
  # 3D 场景物件
  - id: BLDG_BASE_01
    type: 3d_prop
    file: models/building_base_01.glb
    description: "Military base, simple low-poly"
    size_kb: 320
    
  # 粒子特效（PlayCanvas 粒子系统 JSON）
  - id: FX_EXPLOSION_01
    type: particle_fx
    file: fx/explosion_01.json
    duration_sec: 1.2
    description: "Medium-scale explosion with smoke trail"
    
  # 2D 图像
  - id: IMG_LOGO_BRAND
    type: 2d_image
    file: images_2d/logo_brand.png
    dimensions: [512, 512]
    
  # 音频
  - id: BGM_MARCH
    type: bgm
    file: audio/bgm_march.mp3
    duration_sec: 30
    
  - id: SFX_EXPLOSION
    type: sfx
    file: audio/sfx_explosion.mp3
    duration_sec: 1.0
    
  - id: FONT_BRAND
    type: font
    file: fonts/brand_font.woff2
```

#### 7.4.3 上传方式

- **命令行阶段（阶段 B 早期）**：用户把 `assets_library/` 目录放到项目根，在 `product_brief` 里指定路径
- **Web 工作台阶段（阶段 B 后期）**：Web 界面拖拽上传 + 自动生成 manifest（基于文件名和目录结构）

### 7.5 预置素材库（presets）

系统预置的通用资产，所有项目可直接引用：

```
presets/
├── manifest.yaml
├── ui/                          # 通用 UI 元素（按钮、图标、进度条）
├── sfx/                         # 通用音效（按钮点击、成功、失败、倒计时）
├── bgm/                         # 无版权或已获授权的通用 BGM
├── fx/                          # 通用粒子特效（爆炸、光圈、拾取）
└── fonts/                       # 常用字体（含子集化版本）
```

预置库规模预期：
- MVP 阶段：约 50 个常用 UI + 20 个音效 + 10 个 BGM + 15 个 FX
- 阶段 B 末期：扩到 200+

### 7.6 2D AI 生成路径

（沿用 v1.0 的 Flux / SD + ControlNet + rembg + cwebp 流水线，不变）

### 7.7 美术风格包设计

（沿用 v1.0，**仅 2D AI 生成路径使用**。3D 走资产复用，不需要风格包）

### 7.8 3D 资产处理（v1.1 新增）

3D 资产不做生成，只做**校验、优化、打包**：

| 步骤 | 做什么 | 工具 |
|---|---|---|
| 合规校验 | 检查 glb 文件完整性、polycount 是否超限、贴图是否内嵌 | gltf-validator |
| 贴图压缩 | PNG 贴图转 KTX2/basis 压缩格式 | toktx |
| 减面（可选） | 用户模型超预算时，自动减面到目标面数，**产出前询问用户是否接受** | Blender 脚本（decimate） |
| 动画裁剪 | 只保留 playable_config 声明的 animations_used，删除未用动画 | gltf-transform |
| 重打包 | 多个 glb 合并为单 bundle（减少 HTTP 请求） | gltf-transform |

**重要约束**：3D 减面会损失细节，**默认不自动减面**，而是报告超标、让用户决定：

- 用户模型 2MB，预算 1.5MB → 报告："您的 CHAR_SOLDIER_01 超出分配 0.5MB，可选处理：(A) 自动减面到目标（品质损失）(B) 用户手工优化 (C) 提升包体档位"
- 用户勾选 A 才执行自动减面

### 7.9 风格一致性保证（v1.1 分路处理）

- **2D AI 生成路径**：沿用 v1.0 的三层保证（prompt 锚定 + ControlNet + 生成后校验）
- **3D 资产复用路径**：信任用户资产一致性，不做风格检查（用户自己的游戏资产风格一定自洽）
- **混合场景（2D UI + 3D 主场景）**：要求用户在 manifest 里声明 `style_hint`（如 "realistic" / "cartoon" / "low_poly"），2D UI 生成时按这个风格锚定

### 7.10 包体压缩策略

| 资源类型 | 压缩手段 | 预期压缩率 |
|---|---|---|
| PNG 精灵图 | 转 webp（quality 80） | 60-80% |
| 高分辨率场景 | 降采样 + webp | 70-90% |
| **glb 模型** | gltf-transform 优化 + KTX2 贴图 | 30-50% |
| **glb 动画** | 按使用清单裁剪 | 可省 40-70% |
| BGM | 转 MP3 CBR 96kbps | 显著缩减 |
| 音效 | 转 MP3 CBR 128kbps，剪到 ≤2s | 显著缩减 |
| 字体 | 子集化 | 80-95% |

### 7.11 输出

```
assets/
├── models/                           # 3D 模型（仅 3D 档）
│   ├── bundle.glb                    # 合并打包
│   └── bundle.manifest.json
├── images/
│   ├── background.webp
│   ├── character_01.webp
│   └── ui_button_cta.webp
├── audio/
│   ├── bgm.mp3
│   └── sfx_*.mp3
├── fonts/
│   └── main_font_subset.woff2
├── fx/                               # 3D 粒子配置
│   └── explosion_01.json
└── manifest.json                     # 每个文件的大小、来源、已用预算
```

`manifest.json` 的 `source` 字段记录每个产出资产的来源（reuse / generate_2d / preset），便于追溯和计费。

### 7.12 验收标准

- 所有 slot 要求的资产文件都已生成或复用
- 素材总大小 ≤ 分配的各类预算
- **同一组素材的美术风格视觉一致**（人工肉眼判断）
- 2D 图片格式为 webp、音频格式为 mp3、3D 模型格式为 glb
- manifest.json 包含完整的文件清单、大小、来源

---

## 八、模块 ④ · 代码生成（v1.1 重写）

### 8.1 模块定位

**P1 重要模块**。把模块 ② 的逻辑规格和模块 ③ 的素材，组装成一个真正可以在浏览器里运行的 H5 文件。

**v1.1 核心变化**：从"单一引擎 + 全 Agent 生成"改为"**双轨引擎 + 分层混合**"：
- **引擎双轨**：2D 用 Phaser 3，3D 用 PlayCanvas Engine
- **分层混合**：6 步流水线里只有 2 步用 LLM（逻辑定制 + QA 修复），其余 4 步是确定性 Python 脚本；避免把模板加载、素材内联这种确定性工作交给 LLM 的反模式

### 8.2 输入

| 输入项 | 来源 | 格式 |
|---|---|---|
| 逻辑配置 | 模块 ② 的 playable_config.json | JSON（含 `engine` 字段决定走 2D/3D 路径） |
| 逻辑规格文档 | 模块 ② 的 playable_spec.md | Markdown |
| 素材文件包 | 模块 ③ 的 assets/ 目录 | 文件夹 |
| 可玩模板源码 | 系统预置的模板库（2D/3D 双轨） | Phaser 3 项目 / PlayCanvas 项目 |
| LLM Provider 配置 | config/llm_providers.yaml | YAML |

### 8.3 技术框架选择：双轨

#### 2D 轨：Phaser 3

**选择理由**（沿用 v1.0）：
1. H5 游戏领域最成熟的框架，社区大、文档好
2. LLM（包括 Claude 和 GPT）见过大量 Phaser 代码，生成质量高
3. 压缩后约 200KB，在 5MB 预算内完全可接受
4. 支持 Canvas 和 WebGL 双渲染，兼容性好

#### 3D 轨：PlayCanvas Engine（v1.1 新增）

**选择理由**：
1. AppLovin SparkLabs 官方推荐引擎，生态成熟
2. 引擎压缩后约 500KB，8MB 预算可接受
3. glb 原生加载支持好
4. WebGL 兼容性优于 Babylon.js
5. 粒子系统、后处理、灯光烘焙都已内置

**不选择的替代方案**：
- Three.js（~180KB）：更轻但需要自己搭场景管理、相机、灯光，生成难度大
- Babylon.js（~1.5MB）：功能全但太重，吃掉大量包体预算
- Unity WebGL：打包体积 5MB+ 起步，超预算
- Cocos 3D：生态以中国厂商为主，英文 LLM 训练数据少，生成质量差

### 8.4 代码生成流水线（v1.1 分层架构）

```
playable_config.json + spec.md + assets/
        │
        ▼  [由 engine 字段决定 2D/3D 路径]
┌────────────────────────────────────┐
│ Step 1: template_loader            │  ← 纯 Python 脚本
│   复制 templates/TPL_XXX/ 骨架     │
└────────┬───────────────────────────┘
         ▼
┌────────────────────────────────────┐
│ Step 2: param_injector             │  ← 纯 Python 脚本
│   把 config.params 写入模板配置文件 │
└────────┬───────────────────────────┘
         ▼
┌────────────────────────────────────┐
│ Step 3: asset_inliner              │  ← 纯 Python 脚本
│   图/音频/glb → base64 或 URL 替换  │
└────────┬───────────────────────────┘
         ▼
┌────────────────────────────────────┐
│ Step 4: logic_customizer           │  ← LLM 介入点 1
│   基于 spec.md 修改交互 handler 和  │
│   动画时序 / 失败分支               │
│                                    │
│   Provider: 按 agent_bindings 配置  │
│   默认 MiniMax / 可切 Claude       │
└────────┬───────────────────────────┘
         ▼
┌────────────────────────────────────┐
│ Step 5: bundler                    │  ← 纯 Python 脚本
│   esbuild/rollup: minify + bundle  │
│   单文件 HTML                      │
└────────┬───────────────────────────┘
         ▼
┌────────────────────────────────────┐
│ Step 6: qa_runner + qa_fixer       │  ← LLM 介入点 2
│   Puppeteer 跑 → 发现问题 →        │
│   LLM 定位 → 修改 → 重跑           │
│   最多 3 轮，修不好标 need_human   │
└────────┬───────────────────────────┘
         ▼
   playable.html
   (≤ 选定档位)
```

**架构原则**：
- 确定性工作（Step 1/2/3/5）用 Python 脚本实现，0 LLM 调用
- 创造性工作（Step 4/6）才调用 LLM，且 prompt 独立在 `prompts/` 目录维护
- LLM Provider 可通过 `config/llm_providers.yaml` 切换，不写死

### 8.5 LLM 在代码生成中的使用模式（v1.1 新增）

模块 ④ 的 LLM 调用分两档，对 Provider 要求不同：

#### L2 · 单轮代码生成（Step 4：逻辑定制）

- **场景**：根据 spec.md 生成或修改一个 JS 文件（几百行）
- **调用方式**：标准 Chat Completion，一次性输入 spec + 原始代码，输出修改后的代码
- **对 Provider 要求**：Chat 能力 + 长输出（建议 16K+ tokens）
- **可用 Provider**：MiniMax / Kimi / Doubao / Claude 都能做，质量有梯度（Claude > Kimi ≈ MiniMax > Doubao）
- **默认**：MiniMax（与其他模块一致）

#### L3 · 多轮 Agentic 代码修改（Step 6：QA 修复循环）

- **场景**：QA 报告发现帧率/触控/包体问题，Agent 读代码、找热点、精准 Edit、重跑 QA，最多 3 轮
- **调用方式**：
  - 若 Provider = Claude：使用 Claude Agent SDK（原生 Tool Use + 会话管理）
  - 若 Provider = 其他：自研轻量 Agent Loop（function calling + 工具白名单 + max_turns + 预算护栏）
- **对 Provider 要求**：稳定的 Function Calling + 精准 Diff 能力
- **可用 Provider**：
  - Claude（Agent SDK）：通过率 ~85%
  - Kimi / MiniMax（function calling）：通过率 ~40-50%
  - Doubao：通过率更低（function calling 生态不够成熟）
- **默认**：MiniMax（MVP 阶段先验证链路，后续按需切换）
- **降级策略**：若 3 轮修不通过，产出 `need_human_review.md`，暂停自动化等待人工介入

### 8.6 自动 QA Agent

代码生成后，自动 QA Agent 在无头浏览器（Puppeteer）中运行 H5 文件，检查以下项目：

| 检查项 | 标准 | 失败处理 |
|---|---|---|
| 页面加载 | 3 秒内完成 | 优化资源加载顺序 |
| 帧率 | 稳定 ≥ 30fps | 减少动效复杂度 / 3D 降 LOD |
| 包体大小 | ≤ 选定档位 | 进一步压缩或裁剪素材 |
| 触控响应 | 点击 / 拖拽可正常触发 | 修复事件绑定 |
| 全流程可完成 | 从加载到 CTA 能正常走完 | 修复状态机 bug |
| CTA 跳转 | 点击 CTA 能触发目标 URL | 修复链接配置 |
| 移动端适配 | 375x667 至 428x926 均正常 | 修复布局响应式 |
| **3D 内存占用（3D 档）** | 堆内存 ≤ 200MB | 贴图分辨率降级 / 减面 |

QA Agent 按 Step 6 的 L3 模式工作，自动修复常见问题；3 轮修复仍未通过则标记为"需要人工介入"。

### 8.7 录屏视频生成

QA 通过、人工评审确认后，进入录屏阶段：

1. **加载模块 ② 产出的演示脚本** (demo_script.json)
2. **在无头浏览器中启动切片**，按脚本程序化触发操作事件
3. **录屏**：使用 Puppeteer 的 screencast API 或 FFmpeg 录制
4. **剪辑**：按 6s / 15s / 30s 三个时长版本裁剪
5. **后处理**：叠加 BGM、字幕条、CTA 角标（可选多变体）
6. **输出**：多个 mp4 文件

### 8.8 输出

```
delivery/
├── playable.html              ← H5 可玩切片（单文件）
├── video_6s.mp4               ← 6 秒贴片视频
├── video_15s.mp4              ← 15 秒贴片视频
├── video_30s.mp4              ← 30 秒贴片视频
├── qa_report.json             ← QA 检查报告
├── size_report.json           ← 包体预算使用报告
├── llm_usage.json             ← v1.1 新增：本次 LLM 调用记录（provider/tokens/cost）
└── manifest.json              ← 交付物清单
```

### 8.9 验收标准

- playable.html 在 Chrome / Safari 移动端模拟器中可正常运行
- 总文件大小 ≤ 选定档位
- QA 报告全部通过
- 视频和切片内容强关联
- 三个时长版本的视频节奏清晰
- LLM 调用成本和耗时在记录范围内（Step 4 单轮 ≤ 30s，Step 6 3 轮 ≤ 3min）

---

## 九、模块 ⑤ · 平台接入（P2 远期）

（沿用 v1.0，不展开。重点是 MVP 阶段不开发，交付物由用户手动上传）

v1.1 补充：3D 档交付物**只建议投放 AppLovin / Unity Ads**，Google / Meta / TikTok 的 5MB 硬限制仅支持 2D 档。

---

## 十、模块 ⑥ · 数据闭环（P2 远期）

（沿用 v1.0，不展开）

---

## 十一、LLM Provider 策略（v1.1 新增章节）

### 11.1 设计目标

- **不锁定单一模型厂商**：MVP 期国内 LLM 迭代很快，半年内领先者可能更换
- **按任务选最合适的 Provider**：创意策划可以用便宜的，代码生成可以用贵的但质量好的
- **用户可配置、可覆盖**：PM 能在 yaml 和命令行两层切换

### 11.2 三档 LLM 调用需求

项目里的 LLM 调用按能力需求分三档：

| 档位 | 场景 | 技术要求 | 哪些 Provider 能做 |
|---|---|---|---|
| **L1 · 纯文本生成** | 创意 / 设计文档 / 预览页 | Chat Completion | MiniMax / Kimi / Doubao / Claude 全部 |
| **L2 · 单轮代码生成** | 模块 ④ Step 4 | Chat + 长输出 | 同上，**质量有梯度** |
| **L3 · 多轮 Agentic 修改** | 模块 ④ Step 6 | Tool Use + 多轮对话 | Claude（最佳）/ Kimi / MiniMax（function calling 可用但不稳） |

### 11.3 配置文件 Schema

```yaml
# config/llm_providers.yaml

providers:
  minimax:
    type: openai_compatible
    base_url: https://api.minimax.chat/v1
    api_key_env: MINIMAX_API_KEY
    default_model: MiniMax-M2.7-highspeed
    capabilities: [L1, L2, L3]
    default_max_tokens: 8000
    
  kimi:
    type: openai_compatible
    base_url: https://api.moonshot.cn/v1
    api_key_env: KIMI_API_KEY
    default_model: moonshot-v1-32k
    capabilities: [L1, L2, L3]
    
  doubao:
    type: openai_compatible
    base_url: https://ark.cn-beijing.volces.com/api/v3
    api_key_env: DOUBAO_API_KEY
    default_model: doubao-pro-32k
    capabilities: [L1, L2]     # L3 能力弱，不推荐
    
  claude:
    type: anthropic            # 特殊标记，触发 Agent SDK
    api_key_env: ANTHROPIC_API_KEY
    default_model: claude-sonnet-4-5
    capabilities: [L1, L2, L3_native]   # L3_native = 原生 Agent SDK

# 每个 Agent 任务绑定哪个 Provider
agent_bindings:
  creative_agent: minimax
  spec_agent: minimax
  preview_agent: minimax
  code_customizer: minimax    # 默认 MVP 与其他 Agent 一致；可按需切到 claude
  qa_fixer: minimax           # 同上

# 全局覆盖
global_override: null         # 命令行 --provider 可设置

# 预算护栏
budget:
  max_tokens_per_run: 500000
  max_cost_usd_per_run: 5.0
```

### 11.4 命令行使用

```bash
# 默认按配置跑
python -m src.main inputs/example_slg.yaml

# 一键切换所有 Agent 到 Kimi
python -m src.main inputs/example_slg.yaml --provider kimi

# 只把代码生成换到 Claude
python -m src.main inputs/example_slg.yaml --code-provider claude
```

### 11.5 实现节奏

- **阶段 A（已完成）**：`src/llm_client.py` 单一 Provider，硬编码 MiniMax
- **阶段 B-1（阶段 B 起手先做）**：L1/L2 Provider 抽象，重构 `llm_client.py`，支持 4 家切换
- **阶段 B-2（阶段 B 中期）**：L3 Agentic 抽象：Claude 走官方 SDK、其他走自研 Agent Loop

### 11.6 风险

- **Provider 质量不对齐**：同样的 prompt 在不同 Provider 上结果差异可能很大；缓解：prompts/ 下按 Provider 维护变体（`creative_director.minimax.md` / `creative_director.kimi.md`）
- **Agent SDK 依赖 Anthropic**：使用 Claude 路径时需 ANTHROPIC_API_KEY，可能触发企业合规审查；缓解：默认走 MiniMax，Claude 仅作可选项
- **Function Calling 不稳**：国产 Provider 的 function calling 偶发失败；缓解：自研 Agent Loop 加严格护栏（JSON schema 校验、无进展检测、max_turns）

---

## 十二、非功能需求

（沿用 v1.0，v1.1 补充如下）

### 12.1 性能要求

| 指标 | 标准 |
|---|---|
| 创意方案生成耗时 | ≤ 90 秒（3 套方案） |
| 设计文档生成耗时 | ≤ 120 秒 |
| H5 切片页面加载时间 | ≤ 3 秒（4G 网络） |
| H5 运行帧率 | ≥ 30fps（中端手机） |
| H5 包体大小 | 2D ≤ 5/8MB · 3D ≤ 8/10MB |
| 素材生成 + 处理耗时 | ≤ 5 分钟（2D AI 生成）/ ≤ 2 分钟（纯 3D 复用）|
| 代码生成 + QA 耗时 | ≤ 10 分钟 |
| 端到端总耗时 | ≤ 30 分钟 |
| **LLM 成本（单次完整运行）** | ≤ $5（默认 MiniMax 约 $1-2；切 Claude 约 $3-5） |

### 12.2 兼容性要求

（沿用 v1.0）

### 12.3 安全与合规

（沿用 v1.0，v1.1 补充）

- **用户上传资产版权**（v1.1 新增）：manifest.yaml 的 `rights` 字段要求用户声明版权归属；`licensed` 或 `free` 资产要求附带授权证明文件

---

## 十三、开发路线图

### 13.1 分阶段交付计划

| 阶段 | 内容 | 预估周期 | 交付物 |
|---|---|---|---|
| A (已完成) | 模块 ①② 的 MVP | 3-4 周 | 创意方案 + 设计文档 + 预览页 |
| **B-1（v1.1 更新）** | LLM Provider 抽象层 + 2D 模板（TPL_TAP_2D） | 2-3 周 | 多 Provider 可切换 + 第一个 2D 模板跑通 |
| **B-2** | 素材三路流水线（2D AI + 3D 复用 + 预置）| 3-4 周 | 资产库读写 + Flux API + 预置库 |
| **B-3** | 2D 代码生成 pipeline + 自动 QA | 3-4 周 | Phaser 2D 可玩 H5 自动产出 |
| **B-4（v1.1 新增）** | 3D 模板（TPL_TAP_3D / TPL_DRAG_3D）+ PlayCanvas 引擎接入 | 3-5 周 | 3D 可玩 H5 自动产出 |
| **B-5** | Web 工作台 + 资产上传 UI | 2-3 周 | 操作界面 + 资产管理 |
| C | 录屏视频 + QA 自动化增强 | 4-6 周 | 贴片视频 + 多轮自修复 |
| D | 模块 ⑤⑥ + SaaS 化 | 3-6 个月 | 平台接入 + 数据闭环 + 多用户 |

**阶段 B 总计 13-19 周**（相比 v1.0 的 6-10 周大幅延长），主要增量来自 3D 轨和资产库系统。

### 13.2 从单人到团队的转折点

当以下任意一个条件满足时，应该停止单人开发，开始寻找合作者：

1. 已有 1-2 个真实客户愿意付费使用（商业验证通过）
2. **进入 B-4（3D 模板开发）**（v1.1 新增）：3D 模板涉及 PlayCanvas 引擎、相机调度、光照、粒子，单人 + Claude Code 做完成本极高，强烈建议引入 3D/TA
3. 可玩模板库需要超过 3 个模板
4. 需要上线多用户版本或部署到公网
5. 自己做到 B-3 仍然没有产出可运行的 2D H5

---

## 十四、成功指标

（沿用 v1.0）

---

## 十五、风险与应对（v1.1 更新）

| 风险 | 严重程度 | 概率 | 应对策略 |
|---|---|---|---|
| 创意 Agent 质量不达预期 | 高 | 中 | 80% 归因于案例库质量，持续投入案例采集和标注 |
| AIGC 2D 素材风格不一致 | 高 | 高 | 限制预设风格包数量（2-3 种），用 ControlNet 约束 |
| Phaser 代码生成质量不稳定 | 中 | 高 | 用模板 + 参数填充代替纯生成，控制 Agent 自由度 |
| **PlayCanvas 3D 模板开发难度高**（v1.1） | **高** | **高** | 限定 3D 模板数量（起步 3 个），优先引入 3D/TA 合作者；必要时延后 3D 到阶段 C |
| **用户 3D 资产质量参差不齐**（v1.1） | **中** | **高** | manifest 强制声明元数据；提供 glb 校验工具；包体超标时让用户选处理方式 |
| **用户 3D 资产版权风险**（v1.1） | **中** | **中** | manifest.rights 字段强制声明；产出打水印注明资产归属 |
| 包体超标难以压缩 | 中 | 中 | 从创意阶段就约束资产数量，宁可简洁也不超标 |
| 单人开发战线过长 | 高 | 高 | 严格分阶段，每阶段有明确的"继续/停止"决策点 |
| 市场竞争加剧 | 中 | 中 | 快速验证、快速迭代，先占据"创意 Agent + 资产编排"这个差异化位置 |
| 广告平台政策变化 | 低 | 低 | 模块 ⑤ 做适配器模式，新平台独立开发 |
| **LLM Provider 质量漂移**（v1.1） | 中 | 中 | 多 Provider 架构支持快速切换；每次发布前跑一次 Provider 对比测试 |
| **Claude API 企业合规审批**（v1.1） | 低 | 中 | 默认路径走国产 Provider，Claude 仅作可选 |

---

## 十六、竞品与差异化（v1.1 更新）

### 16.1 已知竞品

（沿用 v1.0）

### 16.2 PlayMaker 的差异化定位

**核心差异 A：AI-native 的创意引擎**（沿用 v1.0）

**核心差异 B：资产编排复用**（v1.1 新增，与众不同的重要定位）

竞品（Luna Labs / SparkLabs 等）的美术资产要么靠模板库预设、要么靠人工外包。PlayMaker 通过**资产库接入**支持：

- 游戏厂商**把自己游戏已建好的 3D 资产直接拿来做广告**，一套资产服务多个创意
- 美术 TA 从"被动接需求"变为"管理资产库被复用"，产能放大
- 买量团队不再受限于"美术排期"，随时可基于已有资产生成新素材

这个差异是竞品短期内难以复制的——因为它要求产品**理解游戏资产的结构（骨骼/动画/粒子）**，这是纯买量工具方做不到的。

**次要差异：端到端 + 包体预算贯穿 + LLM 选型自由**

---

## 十七、开放问题（v1.1 更新）

以下问题在当前阶段尚无最优解，需要在后续开发和验证过程中逐步明确：

1. **可玩模板库由谁开发？**（沿用 v1.0）2D 模板单人 + Claude Code 可做；3D 模板**强烈建议引入专业 3D/TA 合作者**
2. **AIGC 服务选哪家？** Flux / SD / Midjourney 实测对比，阶段 B-2 启动前完成
3. **定价模型怎么设计？** 按生成次数 / 按月订阅 / 按投放效果分成
4. **案例灵感库的数据来源长期怎么解决？** 短期手工 + 内部经验，长期考虑和广大大、AppGrowing 合作
5. **是否支持非游戏品类？** 试玩广告也可用于电商、教育、金融，扩品类是增长空间但要重建案例库
6. **和 GuangWorkflow 平台的集成深度？** 阶段 B 明确
7. **（v1.1 新增）3D 资产上传的用户工作流**：命令行阶段用户要不要手写 manifest.yaml，还是提供 "从 Unity / UE 项目自动导出" 的工具？
8. **（v1.1 新增）粒子特效的跨引擎转换**：用户的游戏用 Unity 做特效，转到 PlayCanvas 几乎是重写；是否要预置特效库覆盖主要场景，让用户"选特效"而不是"导入特效"？
9. **（v1.1 新增）LLM 预算治理**：企业用户用多 Provider 时，成本归属怎么分摊？

---

## 附录

### A. 产品画像示例（SLG，v1.1 格式）

```yaml
product_brief:
  game_name: "Last War: Survival"
  category: SLG
  sub_category: 战争策略
  target_audience:
    age_range: "25-45"
    gender: "男性为主"
    tags: ["硬核玩家", "策略爱好者"]
  emotion_tone: ["策略感", "掌控欲", "逆转爽感"]
  conversion_goal: "下载安装"
  style_preference: "低多边形"
  size_tier: "compact_8mb_3d"
  brand_colors: ["#C0392B", "#1C2833"]
  prohibited_elements: ["血腥", "真实枪支特写"]
  assets_library: "assets_library/manifest.yaml"   # v1.1 指向用户资产库
  additional_notes: "广告保留压迫感 + 决策感 + 翻盘感三种情绪"
```

### B. 产品画像示例（休闲，2D 档）

```yaml
product_brief:
  game_name: "弹壳特攻队"
  category: 休闲
  sub_category: "Roguelike 射击"
  target_audience:
    age_range: "16-30"
    tags: ["休闲碎片时间", "肉鸽爱好者"]
  emotion_tone: ["爽快感", "成长反馈", "解压"]
  conversion_goal: "下载安装"
  style_preference: "像素风"
  size_tier: "standard_5mb"
  prohibited_elements: ["血腥画面"]
  # 不用资产库，全部靠 AI 生成 2D
```

### C. 可玩模板接口规范（2D 示例）

（沿用 v1.0）

### D. 可玩模板接口规范（3D 示例，v1.1 新增）

```javascript
class Playable3DTemplate extends pc.Application {
  async loadConfig(config) { /* 解析 playable_config.json */ }
  async loadAssets(manifest) { /* 加载 glb / 贴图 / 粒子 / 音频 */ }
  setupScene() { /* 相机 / 灯光 / 天空盒 / 后处理 */ }
  setupGameplay() { /* 交互逻辑 + 状态机 */ }
  setupCTA(ctaConfig) { /* CTA 面板 */ }
  startGame() {}
  endGame(result) {}
  showCTA() {}
  
  // 必须触发的事件（供 QA 和录屏使用）
  // 'game:loaded' / 'game:started' / 'game:ended' / 'cta:shown' / 'cta:clicked'
}
```

### E. assets_library/manifest.yaml 完整示例（v1.1 新增）

```yaml
manifest_version: "1.0"
project: "Last War: Survival"
style_hint: "realistic"    # 全局风格提示，2D UI 生成时参考

assets:
  - id: CHAR_SOLDIER_01
    type: 3d_character
    file: models/soldier_01.glb
    description: "Modern infantry soldier, full combat gear"
    animations: [idle, run, shoot, die, wave]
    polycount: 8500
    bbox: [1.0, 1.8, 0.5]
    size_kb: 640
    rights: "company_owned"
    tags: [military, realistic, human]
    
  - id: CHAR_TANK_01
    type: 3d_prop
    file: models/tank_01.glb
    description: "Light armored tank, modern"
    animations: [idle, move, fire]
    size_kb: 920
    
  - id: FX_EXPLOSION_LARGE
    type: particle_fx
    file: fx/explosion_large.json
    duration_sec: 1.5
    
  - id: FX_MUZZLE_FLASH
    type: particle_fx
    file: fx/muzzle_flash.json
    duration_sec: 0.2
    
  - id: IMG_LOGO_BRAND
    type: 2d_image
    file: images_2d/logo_brand.png
    dimensions: [512, 512]
    
  - id: BGM_BATTLE_LOOP
    type: bgm
    file: audio/battle_loop.mp3
    duration_sec: 30
    loopable: true
    
  - id: SFX_EXPLOSION
    type: sfx
    file: audio/explosion.mp3
    duration_sec: 1.2
    
  - id: FONT_BRAND
    type: font
    file: fonts/brand_font.woff2
    subset: "ascii+chinese_common"
```

### F. config/llm_providers.yaml 完整示例（v1.1 新增）

（见 11.3 节）

### G. 文档版本历史

| 版本 | 日期 | 变更说明 |
|---|---|---|
| v1.0 内部讨论稿 | 2026-04-18 | 初稿，覆盖六大模块完整设计 |
| **v1.1 架构更新版** | **2026-04-20** | **模块 ③ 改为资产三路分发；模块 ④ 双轨引擎 + 分层混合；新增第十一章 LLM Provider 策略；包体档位扩 3D；开发路线图细化阶段 B 为 B1-B5** |
