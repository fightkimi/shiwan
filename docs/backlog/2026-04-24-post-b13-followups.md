---
priority: P2
status: open
---

# Stage B13 收尾后的遗留跟进项

**创建日期**：2026-04-24
**背景**：2026-04-24 的"整体优化"轮做了 workbench 抽模板 / session 预算闸门 / 文档对齐 / UX bug 修复。过程中发现几项不紧急但值得记账的事，在此沉淀，避免遗忘。

## P2 · 工作台步骤诚实升级

**现状**：工作台"生成进度"面板的 4 个步骤（创意方案 / 试玩规格 / 素材准备 / 页面预览）在 run 期间全部标成"排队中"，完成后全部标"已完成"。**没做到单步实时高亮**，因为 `src/playable_pipeline.py` 的三段式调用是阻塞的，没有 progress callback 通道。

**要做的事**：
1. 给 `playable_pipeline.run_full_playable()` 加 `progress_cb: Callable[[str, str], None]` 参数（step_key, message）
2. 穿到 `creative_agent` → `spec_agent` → `prepare_assets` → `generate_placeholder_assets` → `build_playable` 五个阶段，每段进入时 cb("idea", "创意方案生成中...")
3. `workbench_server._start_job` 的 runner 把 cb 收到的 step 写入 `JOBS[job_id]["current_step"]`
4. 前端 pollJob 读 `job.current_step` 点亮对应 `.step.active`，其他的维持 `.step`（待生成）或 `.step.done`

**收益**：用户跑 3 分钟的 Stage A 流程时能看到当前在哪一步，不再盯着 spinning text。

**成本估算**：~60-100 行代码 + 回归用例 1-2 个

## P2 · asset_injector 测试覆盖补齐

**现状**：`tests/test_asset_injector.py` 只有 1 个快速路径用例，以下分支没覆盖：

- `assets/manifest.json` 完全不存在 → 应降级为空 assets 结构（当前行为可能直接 FileNotFoundError）
- manifest 里素材记录了 `output_file` 但该文件实际不存在 → 应该 skip 不报错
- 素材文件超大（单文件 > size_budget 的 50%）→ 是否该警告？当前是直接内嵌
- `generated_placeholder_2d` 状态但 `actual_size_kb` 缺失 → 边界

**收益**：这些路径在 workbench 长期运行中会被触发（用户手动删过 assets/ 或改过 manifest），出 bug 就是 500 错误页。

**成本估算**：3-5 个用例，~50 行测试代码

## P3 · 取消运行中的任务

**现状**：`_start_job` 用 daemon Thread 跑，没预留取消通道。用户点错一次 = 等跑完。

**要做的事**：
1. JOBS 字段加 `cancel_requested: bool`
2. pipeline 每个阶段入口检查一次（不能做到强制中断 LLM 请求）
3. 前端加 "取消"按钮

**收益**：PM 手滑时能止血。
**成本估算**：中等。LLM 请求本身不可取消是硬限制，只能在阶段边界检查。

## P3 · 后端错误信息给前端 toast 降级

**现状**：后端抛异常后前端的 `.status.error` 红色块 OK，但没有 toast 层级的临时提示。失败后用户很容易错过错误信息直接再点一次按钮。

**要做的事**：
- 失败时自动把错误日志路径（`error_log_path`）做成可点击链接，点了触发 `loadFile(errorLogPath)` 让用户直接看到 tb

**成本估算**：~10 行 JS

## P3 · workbench `--host 0.0.0.0` 防呆

**现状**：CLI 允许 `--host 0.0.0.0`。本工具定位为本地调试，如果有人误暴露到公网，所有 `outputs/**` 和 `inputs/**` 都会被读。

**要做的事**：
- `main()` 启动时检查 `args.host`，若不是 `127.0.0.1` 或 `localhost` 则打印大横幅警告并要求二次确认（stdin 输入 YES 才继续）

**成本估算**：~15 行代码

## 非本批次的较大任务（参考 CLAUDE.md Stage B14+）

- QA/Fixer L3（Claude Agent SDK 多轮修复）
- TPL_TAP / TPL_SWIPE / TPL_DRAW / TPL_CHOICE 四个模板
- AI 生成 2D 正式接入（当前仅 SVG 占位）
- Claude / Kimi provider adapter 文件落地

以上属于 Stage B14+ 路线，不在本 backlog 的清理范围内。
