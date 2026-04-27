# 一键 playable 构建 CLI（Stage B12）
#
# 用法：
#   python -m src.playable_build <playable_config.json>
#   python -m src.playable_build <playable_config.json> --use-fixtures
#   python -m src.playable_build <playable_config.json> --output <dir>

import argparse
import sys
from pathlib import Path

from src.llm_providers.registry import all_instances, list_providers, set_code_override
from src.playable_pipeline import build_full_playable


def _print_usage_summary(budget=0.5):
    """
    打印本次一键构建中发生的 LLM 用量。
    """
    instances = all_instances()
    if not instances:
        return

    total_cost = 0.0
    has_calls = False
    print("\n" + "-" * 60)
    print("💰 LLM 用量汇总（本次一键构建）")
    print("-" * 60)
    for name, prov in instances.items():
        u = prov.usage
        if u.calls == 0:
            continue
        has_calls = True
        print(
            f"   [{name:<8s}] 调用 {u.calls} 次 | "
            f"in {u.input_tokens:>6d} / out {u.output_tokens:>6d} tokens | "
            f"≈ ${u.cost_usd:.4f}"
        )
        total_cost += u.cost_usd

    if not has_calls:
        print("   本次没有发生 LLM 调用")
    else:
        print(f"   ─────────\n   合计 ≈ ${total_cost:.4f} USD")
        if total_cost > budget:
            print(f"   ⚠️ 超出预算 ${budget:.2f}")
    print("-" * 60)


def _parse_args():
    p = argparse.ArgumentParser(
        description="PlayMaker · 一键 playable 构建 CLI（Stage B12）",
    )
    p.add_argument("config", help="playable_config.json 文件路径")
    p.add_argument(
        "--creative",
        default=None,
        help="创意方案 YAML 路径；不传且非 fixtures 时默认找 config 同目录 creative_proposals.yaml",
    )
    p.add_argument(
        "--output",
        default=None,
        help="输出目录；不传则写到 config 同目录",
    )
    p.add_argument(
        "--assets-context",
        default=None,
        help="assets_context.yaml 路径；不传则由素材阶段自动发现",
    )
    p.add_argument(
        "--presets-manifest",
        default=None,
        help="预置素材库 manifest 路径；不传则使用仓库内 presets/manifest.yaml",
    )
    p.add_argument(
        "--input-snapshot",
        default=None,
        help="input_snapshot.yaml 路径；不传则由素材阶段自动发现",
    )
    p.add_argument(
        "--use-fixtures",
        action="store_true",
        help="跳过 LLM，直接用模板 fixtures 构建 HTML（调试/回归用）",
    )
    p.add_argument(
        "--code-provider",
        default=None,
        help="临时覆盖代码生成 provider（默认按 config/llm_providers.yaml 绑定走）",
    )
    return p.parse_args()


def main():
    args = _parse_args()
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"❌ 找不到 config 文件：{config_path}")
        sys.exit(1)

    creative_yaml = args.creative
    if creative_yaml is None and not args.use_fixtures:
        default_cy = config_path.parent / "creative_proposals.yaml"
        if default_cy.exists():
            creative_yaml = str(default_cy)
            print(f"ℹ️  自动发现创意方案：{default_cy.name}")

    if args.code_provider:
        avail = list_providers()
        if args.code_provider not in avail:
            print(f"❌ 未知 code-provider：{args.code_provider}。可用：{avail}")
            sys.exit(1)
        set_code_override(args.code_provider)
        print(f"🔧 代码生成 provider 覆盖为：{args.code_provider}")

    print("\n🚀 开始一键构建 playable...")
    print(f"   config：{config_path}")
    print(f"   output：{args.output or config_path.parent}")
    print(f"   slots 来源：{'模板 fixtures（跳过 LLM）' if args.use_fixtures else 'LLM 填槽'}")
    if args.assets_context:
        print(f"   assets_context：{args.assets_context}")
    if args.presets_manifest:
        print(f"   presets_manifest：{args.presets_manifest}")
    if args.input_snapshot:
        print(f"   input_snapshot：{args.input_snapshot}")

    try:
        result = build_full_playable(
            str(config_path),
            creative_yaml_path=creative_yaml,
            output_dir=args.output,
            assets_context_path=args.assets_context,
            presets_manifest_path=args.presets_manifest,
            input_snapshot_path=args.input_snapshot,
            use_fixtures=args.use_fixtures,
        )
    except Exception as e:
        print(f"\n❌ 一键构建失败：{e}")
        sys.exit(1)

    assets_summary = result.get("final_assets_summary") or result["assets"]["summary"]
    generation_summary = result["generation"]["summary"]
    build_summary = result["build"].get("assets_summary", {})
    build_result = result["build"]

    print("\n" + "=" * 60)
    print("🎉 一键构建完成！")
    print("=" * 60)
    print(f"   📁 输出目录：{result['output_dir']}")
    print(f"   📦 素材总数：{assets_summary.get('total_assets', 0)} · 状态 {assets_summary.get('status_counts', {})}")
    print(
        f"   🖼️  占位 SVG：{generation_summary['generated_placeholder_2d']} · "
        f"GLB：{generation_summary.get('generated_placeholder_3d', 0)} · "
        f"跳过 {generation_summary['skipped']}"
    )
    print(f"   🧩 HTML 内嵌素材：{build_summary.get('embedded_assets', 0)} 个")
    print(f"   📄 HTML：{build_result['html_path']}")
    print(
        f"   📏 包体：{build_result['size_kb']} KB / 预算 {build_result['limit_kb']} KB "
        f"（余量 {build_result['limit_kb'] - build_result['size_kb']:.0f} KB）"
    )
    print(f"\n💡 打开预览：open '{build_result['html_path']}'")
    print("=" * 60)

    _print_usage_summary()


if __name__ == "__main__":
    main()
