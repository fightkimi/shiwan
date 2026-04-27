# 本地占位素材生成器 CLI（Stage B10+3D）
#
# 用法：
#   python -m src.assets_generate <assets/generation_tasks.json>
#   python -m src.assets_generate <assets/generation_tasks.json> --manifest <assets/manifest.json>

import argparse
import sys
from pathlib import Path

from src.assets_generator import generate_placeholder_assets


def _parse_args():
    p = argparse.ArgumentParser(
        description="PlayMaker · 本地占位素材生成器（2D SVG + 3D GLB）",
    )
    p.add_argument("tasks", help="assets/generation_tasks.json 路径")
    p.add_argument(
        "--manifest",
        default=None,
        help="assets/manifest.json 路径；不传则默认使用 tasks 同目录下的 manifest.json",
    )
    return p.parse_args()


def main():
    args = _parse_args()
    tasks_path = Path(args.tasks)
    if not tasks_path.exists():
        print(f"❌ 找不到 generation_tasks 文件：{tasks_path}")
        sys.exit(1)

    print("\n🎨 开始生成本地占位素材...")
    print(f"   tasks：{tasks_path}")
    if args.manifest:
        print(f"   manifest：{args.manifest}")

    try:
        result = generate_placeholder_assets(
            str(tasks_path),
            manifest_path=args.manifest,
        )
    except Exception as e:
        print(f"\n❌ 占位生成失败：{e}")
        sys.exit(1)

    summary = result["summary"]
    print("\n" + "=" * 60)
    print("🎉 占位素材生成完成！")
    print("=" * 60)
    print(f"   📁 assets：{result['assets_dir']}")
    print(f"   📄 manifest：{result['manifest_path']}")
    print(f"   📄 results：{result['results_path']}")
    print(f"   🖼️  已生成 SVG：{summary['generated_placeholder_2d']}")
    print(f"   🧊 已生成 GLB：{summary.get('generated_placeholder_3d', 0)}")
    print(f"   ⏭️  已跳过任务：{summary['skipped']}")
    print("=" * 60)


if __name__ == "__main__":
    main()
