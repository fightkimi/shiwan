# 代码生成独立 CLI（Stage B2）
#
# 用法：
#   python -m src.build <config.json>                     # 走 LLM 填槽
#   python -m src.build <config.json> --use-fixtures      # 跳过 LLM，用模板 fixtures（调试用）
#   python -m src.build <config.json> --creative <yaml>   # 显式指定 creative YAML
#   python -m src.build <config.json> --output <dir>      # 产出目录
#
# 产出：<output_dir>/playable.html

import argparse
import sys
from pathlib import Path

from src.builders import build_playable
from src.llm_providers.registry import all_instances, list_providers, set_code_override


def _print_usage_summary(budget=0.5):
    """复用 main.py 同款用量汇总（独立入口也要有）"""
    instances = all_instances()
    if not instances:
        return
    total_cost = 0.0
    print("\n" + "-" * 60)
    print("💰 LLM 用量汇总（本次构建）")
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
        total_cost += u.cost_usd
    print(f"   ─────────\n   合计 ≈ ${total_cost:.4f} USD")
    if total_cost > budget:
        print(f"   ⚠️ 超出预算 ${budget:.2f}")
    print("-" * 60)


def _parse_args():
    p = argparse.ArgumentParser(
        description="PlayMaker · 代码生成独立 CLI（Stage B2）",
    )
    p.add_argument("config", help="playable_config.json 文件路径")
    p.add_argument(
        "--creative",
        default=None,
        help="创意方案 YAML 路径（填槽的输入）；不传则默认在 config 同目录找 creative_proposals.yaml",
    )
    p.add_argument(
        "--output",
        default=None,
        help="输出目录；不传则写到 config 同目录",
    )
    p.add_argument(
        "--use-fixtures",
        action="store_true",
        help="跳过 LLM，直接用模板的 fixtures/sample_slots.json（调试/回归用）",
    )
    p.add_argument(
        "--assets-manifest",
        default=None,
        help="assets/manifest.json 路径；不传则默认自动发现 config 同目录下的 assets/manifest.json",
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

    # 默认：同目录找 creative_proposals.yaml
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

    print(f"\n🛠️  开始构建 playable.html...")
    print(f"   config：{config_path}")
    if args.use_fixtures:
        print(f"   slots 来源：模板 fixtures（跳过 LLM）")
    else:
        print(f"   slots 来源：LLM 填槽")
    if args.assets_manifest:
        print(f"   assets：{args.assets_manifest}")

    try:
        result = build_playable(
            config_path=str(config_path),
            creative_yaml_path=creative_yaml,
            output_dir=args.output,
            use_fixtures=args.use_fixtures,
            assets_manifest_path=args.assets_manifest,
        )
    except Exception as e:
        print(f"\n❌ 构建失败：{e}")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("🎉 构建完成！")
    print("=" * 60)
    print(f"   📄 模板：{result['template_id']}")
    print(f"   📄 产出：{result['html_path']}")
    print(
        f"   📏 包体：{result['size_kb']} KB / 预算 {result['limit_kb']} KB "
        f"（余量 {result['limit_kb'] - result['size_kb']:.0f} KB）"
    )
    print(f"   🧩 slots 来源：{result['slots_source']}")
    assets_summary = result.get("assets_summary", {})
    print(
        f"   🖼️  素材内嵌：{assets_summary.get('embedded_assets', 0)} 个"
        f"（跳过 {assets_summary.get('skipped_assets', 0)} 个）"
    )
    print(f"\n💡 打开预览：open '{result['html_path']}'")
    print("=" * 60)

    _print_usage_summary()


if __name__ == "__main__":
    main()
