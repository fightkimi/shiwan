# 命令行入口：串联创意 → 设计文档 → 预览页三段 Agent，一键跑完整流程
#
# 用法：
#   python -m src.main <产品画像文件>                   # 跑完创意后，交互式选方案
#   python -m src.main <产品画像文件> --proposal P001   # 直接指定方案 ID
#   python -m src.main <产品画像文件> --no-preview      # 跳过预览页生成
#
# 每次运行都会在 outputs/<时间戳>/ 下归档：
#   - input_snapshot.yaml         本次输入的产品画像快照
#   - creative_proposals.md       3 套创意方案（人阅读）
#   - creative_proposals.yaml     结构化方案（下游解析）
#   - playable_spec_<ID>.md       选定方案的详细设计文档
#   - preview.html                单文件 HTML 预览页

import argparse
import sys
from pathlib import Path

from src.assets_library import load_assets_context
from src.creative_context_builder import build_creative_context
from src.creative_agent import generate_proposals
from src.preview_agent import generate_preview
from src.spec_agent import generate_spec
from src.llm_providers.registry import (
    all_instances,
    list_providers,
    set_code_override,
    set_global_override,
)
from src.utils import dump_yaml, load_yaml, make_timestamp_dir, normalize_product_brief


def _load_creative_direction(cli_text=None, file_path=None):
    """
    读取人工创意方向。
    支持命令行单行文本和文件，两者同时传入时按换行拼接。
    """
    parts = []
    if cli_text:
        parts.append(str(cli_text).strip())
    if file_path:
        p = Path(file_path)
        if not p.exists():
            raise FileNotFoundError(f"❌ 找不到 creative direction 文件：{p}")
        parts.append(p.read_text(encoding="utf-8").strip())
    text = "\n".join(x for x in parts if x)
    return text or None


def _print_usage_summary(budget_per_run_usd=0.5):
    """
    运行结束时汇总所有已实例化 provider 的 token 消耗和估算成本。
    超过 budget.per_run_usd 时 warn（不 block）。
    """
    instances = all_instances()
    if not instances:
        return
    total_in = total_out = 0
    total_cost = 0.0
    print("\n" + "-" * 60)
    print("💰 LLM 用量汇总（本次运行）")
    print("-" * 60)
    for name, prov in instances.items():
        u = prov.usage
        if u.calls == 0:
            continue
        print(
            f"   [{name:<8s}] 调用 {u.calls} 次 | "
            f"in {u.input_tokens:>6d} / out {u.output_tokens:>6d} tokens | "
            f"≈ ${u.cost_usd:.4f}"
        )
        total_in += u.input_tokens
        total_out += u.output_tokens
        total_cost += u.cost_usd
    print(
        f"   ─────────\n"
        f"   合计：in {total_in} / out {total_out} tokens · ≈ ${total_cost:.4f} USD"
    )
    if total_cost > budget_per_run_usd:
        print(
            f"   ⚠️ 超出单次预算上限 ${budget_per_run_usd:.2f}"
            f"（超 ${total_cost - budget_per_run_usd:.4f}），请关注成本。"
        )
    print("-" * 60)


def _print_proposals_menu(proposals_data):
    """
    打印 3 套方案的简要信息，供用户交互式选择。
    """
    proposals = proposals_data.get("proposals", [])
    print("\n" + "=" * 60)
    print("📋 可选方案")
    print("=" * 60)
    for p in proposals:
        pid = p.get("proposal_id")
        title = p.get("title", "(无标题)")
        one_liner = p.get("playstyle_one_liner", "")
        size = p.get("estimated_size_mb", "?")
        tier = p.get("size_tier", "?")
        print(f"\n  [{pid}] {title}  ({size} MB · {tier})")
        print(f"        玩法：{one_liner}")
    print("\n" + "=" * 60)


def _choose_proposal_interactively(proposals_data):
    """
    让用户从终端输入要选哪套方案。回车默认选 P001。
    """
    proposals = proposals_data.get("proposals", [])
    valid_ids = [p.get("proposal_id") for p in proposals]
    default_id = valid_ids[0] if valid_ids else None

    _print_proposals_menu(proposals_data)

    while True:
        raw = input(
            f"\n👉 请选择要展开设计文档的方案 ID（默认 {default_id}）：\n> "
        ).strip()
        if not raw:
            return default_id
        if raw.upper() in valid_ids:
            return raw.upper()
        print(f"❌ 输入无效，可用 ID：{valid_ids}")


def run_pipeline(
    input_brief_path,
    selected_id=None,
    skip_preview=False,
    base_output_dir="outputs",
    creative_direction_text=None,
):
    """
    端到端跑一次完整流程。

    参数：
        input_brief_path (str | Path): 产品画像 YAML 文件路径
        selected_id (str | None): 预先指定的方案 ID；为 None 则交互式选择
        skip_preview (bool): 是否跳过预览页生成
        base_output_dir (str): 输出根目录，默认 outputs/
        creative_direction_text (str | None): 人工给定的创意方向，可空

    返回值：
        dict: 本次运行的所有产出文件路径
    """
    # Step 0：准备输出目录（带时间戳）
    out_dir = make_timestamp_dir(base_output_dir)
    print(f"\n📁 本次运行的归档目录：{out_dir}")

    # Step 1：读取并快照产品画像
    print("\n[1/4] 读取产品画像...")
    raw_brief = load_yaml(input_brief_path)
    # Schema 归一化：把旧字段映射成 PRD 5.3 的新字段名，让历史 YAML 也能跑
    brief = normalize_product_brief(raw_brief)
    snapshot_path = out_dir / "input_snapshot.yaml"
    dump_yaml(brief, snapshot_path)
    print(f"   ✅ 已快照到 {snapshot_path}")

    assets_context = load_assets_context(
        brief.get("assets_library"),
        base_dir=Path(input_brief_path).resolve().parent,
    )
    assets_context_path = out_dir / "assets_context.yaml"
    dump_yaml(assets_context, assets_context_path)
    if assets_context["enabled"]:
        print(
            "   ✅ 已加载 assets_library："
            f" {assets_context.get('project') or assets_context.get('source_path')}"
            f" · {assets_context['summary']['total_assets']} 项"
        )

    cases_library = load_yaml("config/cases_library.yaml")

    # Step 2：构建 creative_context（Phase 1：本地案例库 + 人工方向）
    print("\n[2/4] 构建创意上下文...")
    creative_context = build_creative_context(
        product_brief=brief,
        cases_library=cases_library,
        human_direction_text=creative_direction_text,
        assets_context=assets_context,
    )
    creative_context_path = out_dir / "creative_context.yaml"
    dump_yaml(creative_context, creative_context_path)
    print(f"   ✅ creative_context 已生成：{creative_context_path}")
    if creative_context["human_direction"]["enabled"]:
        print("   ✅ 已注入人工创意方向：")
        for bullet in creative_context["human_direction"]["bullets"]:
            print(f"      - {bullet}")

    # Step 3：创意 Agent 产出 3 套方案
    print("\n[3/4] 创意策划 Agent 工作中（约 30-60 秒）...")
    creative_result = generate_proposals(
        product_brief=brief,
        cases_library=cases_library,
        output_dir=out_dir,
        creative_context=creative_context,
    )
    proposals_data = creative_result["proposals_data"]

    # Step 4：选定方案（命令行参数 or 交互式）
    if selected_id:
        pid = selected_id.upper()
        # 校验该 ID 存在
        valid_ids = [p.get("proposal_id") for p in proposals_data.get("proposals", [])]
        if pid not in valid_ids:
            raise ValueError(
                f"❌ 命令行传入的 --proposal={selected_id} 不在本次生成的方案里。\n"
                f"可用 ID：{valid_ids}"
            )
        print(f"\n[4/4] 已通过命令行指定方案：{pid}")
    else:
        pid = _choose_proposal_interactively(proposals_data)
        print(f"\n[4/4] 已选定方案：{pid}")

    # Step 5：设计文档 Agent
    print("\n   设计文档 Agent 工作中（约 1-2 分钟）...")
    spec_result = generate_spec(
        product_brief=brief,
        proposals_data=proposals_data,
        proposal_id=pid,
        output_dir=out_dir,
        assets_context=assets_context,
    )

    # Step 6：预览页 Agent（可跳过）
    preview_result = None
    if skip_preview:
        print("\n[5/5] 已跳过预览页生成（--no-preview）")
    else:
        print("\n[5/5] 预览页 Agent 工作中（约 1 分钟）...")
        preview_result = generate_preview(
            product_brief=brief,
            selected_proposal=spec_result["selected_proposal"],
            spec_markdown=spec_result["spec_content"],
            output_dir=out_dir,
        )

    # 汇总打印
    print("\n" + "=" * 60)
    print("🎉 全部完成！本次运行的产出：")
    print("=" * 60)
    print(f"   📁 目录：{out_dir}")
    print(f"   📄 输入快照：input_snapshot.yaml")
    print(f"   📄 资产库摘要：assets_context.yaml")
    print(f"   📄 创意上下文：creative_context.yaml")
    print(f"   📄 创意方案（md）：creative_proposals.md")
    print(f"   📄 创意方案（yaml）：creative_proposals.yaml")
    print(f"   📄 设计文档：playable_spec_{pid}.md")
    if spec_result.get("config_path"):
        print(f"   📄 机器可读配置：playable_config.json")
    if spec_result.get("asset_plan_path"):
        print(f"   📄 素材规划：asset_plan.yaml")
    if preview_result:
        print(f"   🌐 预览页：preview.html")
        print(f"\n💡 打开预览：open '{preview_result['html_path']}'")
    print("=" * 60 + "\n")

    # Stage B1：LLM 用量汇总
    _print_usage_summary()

    return {
        "output_dir": out_dir,
        "input_snapshot": snapshot_path,
        "assets_context": assets_context_path,
        "creative_context": creative_context_path,
        "creative_markdown": creative_result["markdown_path"],
        "creative_yaml": creative_result["yaml_path"],
        "spec_markdown": spec_result["spec_path"],
        "asset_plan": spec_result["asset_plan_path"],
        "preview_html": preview_result["html_path"] if preview_result else None,
        "selected_proposal_id": pid,
    }


def _parse_args():
    parser = argparse.ArgumentParser(
        description="试玩广告创意生成 Agent · 端到端命令行入口",
    )
    parser.add_argument(
        "input",
        help="产品画像 YAML 文件路径（示例：inputs/example_slg.yaml）",
    )
    parser.add_argument(
        "--proposal",
        "-p",
        default=None,
        help="直接指定要展开设计文档的方案 ID（如 P001），不传则交互式选择",
    )
    parser.add_argument(
        "--no-preview",
        action="store_true",
        help="跳过 HTML 预览页的生成（调试时可加速）",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs",
        help="输出根目录，默认 outputs/",
    )
    parser.add_argument(
        "--creative-direction",
        default=None,
        help="人工给定的一句或多句创意方向，优先级高于案例参考。",
    )
    parser.add_argument(
        "--creative-direction-file",
        default=None,
        help="从文件读取人工创意方向（.md/.txt 均可）。",
    )
    parser.add_argument(
        "--provider",
        default=None,
        help=(
            "临时覆盖所有 L1 agent 的 LLM provider（creative/spec/preview）。"
            "可选：minimax / kimi / doubao / claude（Stage B1 阶段仅 minimax 已落地）。"
            "不传则走 config/llm_providers.yaml 的 agent_bindings。"
        ),
    )
    parser.add_argument(
        "--code-provider",
        default=None,
        help="仅覆盖代码生成类 agent（code_customizer / qa_fixer，Stage B2+ 生效）的 provider。",
    )
    return parser.parse_args()


def main():
    args = _parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"❌ 找不到产品画像文件：{input_path}")
        sys.exit(1)

    try:
        creative_direction_text = _load_creative_direction(
            cli_text=args.creative_direction,
            file_path=args.creative_direction_file,
        )
    except Exception as e:
        print(f"\n❌ 读取 creative direction 失败：{e}")
        sys.exit(1)

    # 应用 provider 覆盖（Stage B1 新增）
    if args.provider:
        available = list_providers()
        if args.provider not in available:
            print(f"❌ 未知 provider：{args.provider}。可用：{available}")
            sys.exit(1)
        set_global_override(args.provider)
        print(f"🔧 LLM provider 全局覆盖为：{args.provider}")
    if args.code_provider:
        available = list_providers()
        if args.code_provider not in available:
            print(f"❌ 未知 code-provider：{args.code_provider}。可用：{available}")
            sys.exit(1)
        set_code_override(args.code_provider)
        print(f"🔧 代码生成 provider 覆盖为：{args.code_provider}（Stage B2+ 生效）")

    try:
        run_pipeline(
            input_brief_path=input_path,
            selected_id=args.proposal,
            skip_preview=args.no_preview,
            base_output_dir=args.output_dir,
            creative_direction_text=creative_direction_text,
        )
    except KeyboardInterrupt:
        print("\n\n⚠️  已被用户中断（Ctrl+C）")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ 运行失败：{e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
