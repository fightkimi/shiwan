# Step 3：Jinja2 渲染
#
# 输入：模板入口文件 + slots（可变内容）+ params（视觉参数，取自 manifest 默认值 + config 覆盖）
# 输出：渲染后的完整 HTML 字符串

from pathlib import Path
from typing import Any, Dict, Optional

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from src.builders.asset_injector import empty_assets_context


def inject_params(
    entry_template: Path,
    slots: Dict[str, Any],
    params: Dict[str, Any],
    assets: Optional[Dict[str, Any]] = None,
) -> str:
    """
    用 Jinja2 渲染模板入口文件，返回最终 HTML 字符串。

    参数：
        entry_template: 模板入口文件绝对路径（如 templates/TPL_QUIZ_HTML/skeleton/index.html.j2）
        slots: 可变内容槽位（结构见 manifest.slots）
        params: 视觉/样式参数（结构见 manifest.params）
        assets: 素材上下文（Stage B11），没有素材时传空上下文

    返回：
        渲染后的 HTML 字符串

    异常：
        jinja2.exceptions.UndefinedError: slots/params 中缺少模板引用的字段时抛出
            （StrictUndefined，避免悄悄输出 None 或空串）
    """
    env = Environment(
        loader=FileSystemLoader(str(entry_template.parent)),
        undefined=StrictUndefined,
        trim_blocks=False,
        lstrip_blocks=False,
    )
    template = env.get_template(entry_template.name)
    return template.render(
        slots=slots,
        params=params,
        assets=assets or empty_assets_context(),
    )


def merge_params_with_defaults(
    manifest_params: Dict[str, Any],
    user_params: Dict[str, Any],
) -> Dict[str, Any]:
    """
    把 manifest.params 里声明的默认值和用户传入的 params 合并。
    用户值优先；manifest 默认值作为 fallback。

    manifest.params 结构（见 TPL_QUIZ_HTML/manifest.yaml）：
        params:
          primary_color: { type: string, default: "#2d3748" }
    """
    merged: Dict[str, Any] = {}
    for key, spec in (manifest_params or {}).items():
        if isinstance(spec, dict) and "default" in spec:
            merged[key] = spec["default"]
    # 用户值覆盖
    if user_params:
        merged.update(user_params)
    return merged
