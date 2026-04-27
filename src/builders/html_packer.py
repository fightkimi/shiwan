# Step 4：单文件 HTML 输出 + 包体校验
#
# TPL_QUIZ_HTML 本身就是单文件骨架（CSS/JS 全内联），这一步主要是：
#   1. 把渲染后的 HTML 写入 outputs/<ts>/playable.html
#   2. 校验大小不超过 manifest.template.max_size_mb
#   3. 报告实际大小

from pathlib import Path
from typing import Any, Dict


class PackageSizeExceededError(Exception):
    pass


def pack_html(
    html: str,
    output_dir: Path,
    manifest: Dict[str, Any],
    filename: str = "playable.html",
) -> Dict[str, Any]:
    """
    把 HTML 字符串写入指定目录的 playable.html，并做包体校验。

    返回：
        {
          "path": Path(...),           # 写入文件的绝对路径
          "size_kb": 11.9,             # 实际大小（KB）
          "limit_kb": 1024.0,          # manifest 上限（KB）
          "within_budget": True,       # 是否在预算内
        }
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / filename

    data = html.encode("utf-8")
    out_path.write_bytes(data)

    size_kb = len(data) / 1024
    max_mb = manifest.get("template", {}).get("max_size_mb", 1.0)
    limit_kb = float(max_mb) * 1024
    within = size_kb <= limit_kb

    if not within:
        raise PackageSizeExceededError(
            f"❌ 包体超预算：{size_kb:.1f} KB > 上限 {limit_kb:.0f} KB "
            f"（manifest.template.max_size_mb={max_mb}）"
        )

    return {
        "path": out_path,
        "size_kb": round(size_kb, 2),
        "limit_kb": round(limit_kb, 2),
        "within_budget": within,
    }
