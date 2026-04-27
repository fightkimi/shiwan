# CLI 工具 vs 本地工作台 — 范围与定位澄清

- **日期**：2026-04-23
- **背景**：Stage B13 落地了本地 HTTP 工作台（`src/workbench_server.py` + `src/workbench_static/index.html`），与 `CLAUDE.md` 原文中的"不做图形界面"出现明显张力。需要明确新边界，避免后续滑向 SaaS 产品化。
- **状态**：已确认（与 PM 对齐）

## 一、张力点

原 `CLAUDE.md` 第 18-22 行（Stage A 写的）说：

> **不做什么**：
> - 不生成可运行的 H5 游戏
> - 不生成美术素材
> - **不做图形界面**
> - 不接广告平台 API

Stage B 进度后，以上三条其实都被"有限度地做了"：

| 原 MVP 边界 | Stage B 现状 | 定位 |
|------------|-------------|------|
| 不生成可运行 H5 游戏 | 产出单文件 `playable.html`，可直接跑 | **已突破** —— 这是 PRD v1.1 目标 |
| 不生成美术素材 | SVG 占位 + preset 复制 + assets_library reuse | **有限突破** —— 仅兜底，不是生产级 |
| 不做图形界面 | `src.workbench_server` 本地 HTTP + 单页 HTML | **需要澄清** —— 见下文 |

## 二、决策

### 2.1 Workbench 的定位

**Workbench 是开发者 / PM 的本地调试工具，不是产品界面。**

具体边界：

1. **监听地址**：仅 `127.0.0.1:8765`（默认端口），绝不监听 `0.0.0.0`，不部署到公网
2. **目标用户**：项目 PM 自己 + 贡献者，不对外分发
3. **不做的事**：
   - 不做账号系统 / 多租户 / 权限
   - 不做 UI 打磨（index.html 只追求"能点能看"，不追求视觉）
   - 不引入前端构建工具（React / Vue / Webpack 都不要）
   - 不引入 Web 框架（Flask / FastAPI 都不要，继续用 stdlib）
   - 不做数据库（状态全部走文件系统 `outputs/`）
4. **做的事**（当前范围）：
   - 浏览器端触发 Stage A 全流程
   - 浏览器端触发 Stage B 从 `playable_config.json` 重建
   - iframe 预览 `playable.html`
   - 查看历史归档（`outputs/<timestamp>/`）

### 2.2 CLI 与 Workbench 的关系

**CLI 是一等公民，Workbench 是 CLI 的壳。**

- 所有逻辑沉淀在 `src/*.py`（可被 CLI 单独调用）
- Workbench 的后端 handler 只做：
  1. 解析 HTTP 请求参数
  2. 转成函数调用（等价于 CLI）
  3. 把 CLI 的返回值序列化成 JSON
- 不允许在 workbench_server.py 里写业务逻辑
- 任何新能力先在 CLI 打通，workbench 再加个按钮

### 2.3 CLI 入口的多个命令

当前 Stage B 有 4 个 CLI 入口：`src.build` / `src.assets_build` / `src.assets_generate` / `src.playable_build`

**保留现状**（不合并）。理由见 `docs/specs/2026-04-23-stage-b12-one-command-playable-build.md`：

- `src.playable_build` 是推荐入口（一键完成）
- 其他 3 个 CLI 保留做调试 / 单步回归用（素材编排出问题时能单独跑 assets_build 定位）
- 合并到一个命令 + 多子命令（`src.cli build / assets / generate`）属于包装糖，当前不做

## 三、更新动作

1. 本文件归档决策
2. `CLAUDE.md` 同步更新：
   - "当前阶段" 段落明确 Stage B13 现状
   - "不做什么" 段落改为 MVP 边界的更准确表述
   - "技术栈" 段落补充 stdlib HTTP server 的选择理由

## 四、未来触发重评的信号

如果以下任一情况发生，需要重新评估本决策：

- 外部用户（非项目成员）请求访问 workbench → 说明该做真正的产品
- Workbench 代码超过 1500 行 → 说明该引入框架 / 拆模块
- 出现多人同时用同一个 workbench 实例 → 说明该做多租户
- 需要持久化状态（超出文件系统能承载的复杂度） → 说明该引入 DB

目前这些信号都没出现，继续维持"开发者工具"定位。
