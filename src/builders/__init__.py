# 代码生成流水线（Stage B2）
#
# 分层管线（PRD 第 8 章）：
#   Step 1: template_picker   按 template_id 定位模板目录（确定性）
#   Step 2: slot_filler       LLM L2 填充可变 slots（LLM，Stage B2 任务 3 落地）
#   Step 3: param_injector    Jinja2 渲染（确定性）
#   Step 4: html_packer       单文件输出 + 包体校验（确定性）
#
# 对外入口：build_playable(config_path, ...) → playable.html 路径

from src.builders.pipeline import build_playable

__all__ = ["build_playable"]
