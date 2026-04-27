# 素材阶段独立 CLI（Stage B7）
#
# 用法：
#   python -m src.assets_build <playable_config.json>
#   python -m src.assets_build <playable_config.json> --assets-context <yaml>
#   python -m src.assets_build <playable_config.json> --input-snapshot <yaml>
#   python -m src.assets_build <playable_config.json> --output <dir>

import argparse
import sys
from pathlib import Path

from src.assets_pipeline import prepare_assets


def _parse_args():
    p = argparse.ArgumentParser(
        description="PlayMaker · 素材阶段 CLI（Stage B7）",
    )
    p.add_argument("config", help="playable_config.json 文件路径")
    p.add_argument(
        "--assets-context",
        default=None,
        help="assets_context.yaml 路径；不传则默认在 config 同目录自动发现",
    )
    p.add_argument(
        "--presets-manifest",
        default=None,
        help="预置素材库 manifest 路径；不传则默认用仓库内 presets/manifest.yaml",
    )
    p.add_argument(
        "--input-snapshot",
        default=None,
        help="input_snapshot.yaml 路径；不传则默认在 config 同目录自动发现",
    )
    p.add_argument(
        "--output",
        default=None,
        help="输出目录；不传则默认写到 config 同目录下的 assets/",
    )
    return p.parse_args()


def main():
    args = _parse_args()
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"❌ 找不到 config 文件：{config_path}")
        sys.exit(1)

    print("\n📦 开始准备素材阶段输出...")
    print(f"   config：{config_path}")
    if args.assets_context:
        print(f"   assets_context：{args.assets_context}")
    if args.presets_manifest:
        print(f"   presets_manifest：{args.presets_manifest}")
    if args.input_snapshot:
        print(f"   input_snapshot：{args.input_snapshot}")

    try:
        result = prepare_assets(
            str(config_path),
            assets_context_path=args.assets_context,
            presets_manifest_path=args.presets_manifest,
            input_snapshot_path=args.input_snapshot,
            output_dir=args.output,
        )
    except Exception as e:
        print(f"\n❌ 素材阶段失败：{e}")
        sys.exit(1)

    summary = result["summary"]
    print("\n" + "=" * 60)
    print("🎉 素材阶段完成！")
    print("=" * 60)
    print(f"   📁 输出目录：{result['assets_dir']}")
    print(f"   📄 manifest：{result['manifest_path']}")
    print(f"   📄 报告：{result['report_path']}")
    print(f"   📄 生成任务：{result['generation_tasks_path']}")
    print(f"   📦 总资产：{summary['total_assets']}")
    print(f"   📋 状态统计：{summary['status_counts']}")
    print(f"   📁 已复制文件：{summary['copied_files']}")
    print(f"   📏 已复制大小：{summary['actual_total_kb']} KB")
    print(f"   🧾 待生成任务：{result['generation_tasks_summary']['total_tasks']}")
    print("=" * 60)


if __name__ == "__main__":
    main()
