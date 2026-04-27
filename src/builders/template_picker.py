# Step 1：按 template_id 定位模板目录，读取 manifest + 模板源文件
#
# 约定：
#   templates/<TEMPLATE_ID>/
#     manifest.yaml
#     skeleton/index.html.j2
#     fixtures/sample_slots.json（可选）

from pathlib import Path
from typing import Any, Dict

import yaml

_TEMPLATES_ROOT = Path(__file__).resolve().parent.parent.parent / "templates"


class TemplateNotFoundError(Exception):
    pass


def pick_template(template_id: str) -> Dict[str, Any]:
    """
    根据 template_id 返回模板资源描述。

    返回：
        {
          "id": "TPL_QUIZ_HTML",
          "dir": Path(templates/TPL_QUIZ_HTML),
          "manifest": {...},              # 解析后的 manifest.yaml
          "entry_template": Path(...),    # Jinja2 入口文件绝对路径
          "fixtures_path": Path(...) | None,
        }
    """
    tpl_dir = _TEMPLATES_ROOT / template_id
    if not tpl_dir.is_dir():
        raise TemplateNotFoundError(
            f"❌ 未找到模板目录：{tpl_dir}\n"
            f"   已实现模板：{list_available_templates()}"
        )

    manifest_path = tpl_dir / "manifest.yaml"
    if not manifest_path.exists():
        raise TemplateNotFoundError(
            f"❌ 模板 {template_id} 缺少 manifest.yaml：{manifest_path}"
        )

    with open(manifest_path, encoding="utf-8") as f:
        manifest = yaml.safe_load(f)

    # entry_file 相对模板目录
    entry_rel = manifest.get("template", {}).get("entry_file")
    if not entry_rel:
        raise TemplateNotFoundError(
            f"❌ 模板 {template_id} 的 manifest 未声明 template.entry_file"
        )
    entry_abs = tpl_dir / entry_rel
    if not entry_abs.exists():
        raise TemplateNotFoundError(f"❌ 模板入口文件不存在：{entry_abs}")

    fixtures_rel = manifest.get("template", {}).get("fixtures_file")
    fixtures_abs = tpl_dir / fixtures_rel if fixtures_rel else None
    if fixtures_abs and not fixtures_abs.exists():
        fixtures_abs = None

    return {
        "id": template_id,
        "dir": tpl_dir,
        "manifest": manifest,
        "entry_template": entry_abs,
        "fixtures_path": fixtures_abs,
    }


def list_available_templates() -> list:
    """扫 templates/ 目录列出所有可用模板 ID。"""
    if not _TEMPLATES_ROOT.exists():
        return []
    return sorted(
        d.name for d in _TEMPLATES_ROOT.iterdir()
        if d.is_dir() and (d / "manifest.yaml").exists()
    )


if __name__ == "__main__":
    print(f"可用模板：{list_available_templates()}")
    for tid in list_available_templates():
        info = pick_template(tid)
        print(f"  [{tid}] {info['entry_template'].relative_to(_TEMPLATES_ROOT.parent)} "
              f"| fixtures={bool(info['fixtures_path'])}")
