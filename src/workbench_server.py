# 本地工作台服务（Stage B13）
#
# 目标：
#   - 用浏览器页面验证 Stage A + 一键 playable 构建
#   - 不引入 Flask/FastAPI，保持 MVP 依赖简单

import argparse
import json
import mimetypes
import sys
import threading
import traceback
import uuid
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from src.main import run_pipeline
from src.asset_production import generate_candidates_for_asset, select_candidate_for_asset
from src.builders.template_picker import list_available_templates
from src.creative_library import summarize_creative_library
from src.llm_providers.registry import all_instances, list_providers, set_global_override
from src.playable_pipeline import build_full_playable


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
VIEWABLE_ROOTS = (ROOT / "outputs", ROOT / "inputs", ROOT / "docs")
JOB_LOG_ROOT = ROOT / "outputs" / "workbench" / "_job_logs"
JOBS: Dict[str, Dict[str, Any]] = {}
JOBS_LOCK = threading.Lock()

# Session 级预算闸门：
#   workbench 是长驻进程，用户可能连点"生成"多次。
#   config/llm_providers.yaml 的 per_run_usd 只管单次 run，需要一个跨 job 累计的上限。
#   每次 job 结束把 all_instances() 的累计开销汇总，超阈值就在返回结果里 warn。
SESSION_BUDGET_USD = 2.0   # 可通过 CLI --session-budget 覆盖


_STATIC_DIR = Path(__file__).resolve().parent / "workbench_static"
_INDEX_HTML_PATH = _STATIC_DIR / "index.html"


def _load_workbench_html() -> str:
    """
    读取工作台单页 HTML。
    放到独立文件是为了让 workbench_server.py 回归到纯逻辑模块
    （之前 1115 行里 570+ 行是内联 HTML/CSS/JS，阅读和 diff 都费劲）。
    """
    try:
        return _INDEX_HTML_PATH.read_text(encoding="utf-8")
    except FileNotFoundError as e:
        raise FileNotFoundError(
            f"❌ 找不到工作台页面模板：{_INDEX_HTML_PATH}。"
            f"src/workbench_static/index.html 被删除了？"
        ) from e


WORKBENCH_HTML = _load_workbench_html()


def _relative_label(path: Path) -> str:
    """
    转成便于页面展示的相对路径。
    """
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _safe_project_path(raw_path: str, *, must_exist: bool = True) -> Path:
    """
    把前端传入的路径限制在项目根目录内，避免任意文件读取。
    """
    if not raw_path:
        raise ValueError("缺少文件路径")
    path = Path(raw_path)
    if not path.is_absolute():
        path = ROOT / path
    resolved = path.resolve()
    if ROOT not in resolved.parents and resolved != ROOT:
        raise ValueError(f"路径不在项目目录内：{raw_path}")
    if must_exist and not resolved.exists():
        raise FileNotFoundError(f"找不到文件：{_relative_label(resolved)}")
    return resolved


def _ensure_under(path: Path, roots: tuple) -> None:
    """
    确保 path 位于指定根目录之一。
    """
    for root in roots:
        resolved_root = root.resolve()
        if path == resolved_root or resolved_root in path.parents:
            return
    allowed = ", ".join(_relative_label(root) for root in roots)
    raise ValueError(f"该路径不允许在工作台中访问：{_relative_label(path)}；允许范围：{allowed}")


def _safe_input_path(raw_path: str) -> Path:
    """
    工作台完整运行只允许从 inputs/ 读取产品画像。
    """
    path = _safe_project_path(raw_path)
    _ensure_under(path, (ROOT / "inputs",))
    if path.suffix.lower() not in (".yaml", ".yml"):
        raise ValueError("产品画像必须是 YAML 文件")
    return path


def _safe_output_config_path(raw_path: str) -> Path:
    """
    工作台重建只允许使用 outputs/ 下的 playable_config.json。
    """
    path = _safe_project_path(raw_path)
    _ensure_under(path, (ROOT / "outputs",))
    if path.name != "playable_config.json":
        raise ValueError("请选择 outputs/ 下的 playable_config.json")
    return path


def _safe_view_path(raw_path: str) -> Path:
    """
    页面文本/HTML 预览只允许访问非敏感产物目录。
    """
    path = _safe_project_path(raw_path)
    _ensure_under(path, VIEWABLE_ROOTS)
    if any(part.startswith(".") for part in path.relative_to(ROOT).parts):
        raise ValueError("不允许访问隐藏文件")
    return path


def _list_input_files() -> List[Dict[str, str]]:
    """
    扫描 inputs/*.yaml，供页面选择产品画像。
    """
    items = []
    for path in sorted((ROOT / "inputs").glob("*.yaml")):
        items.append({"path": _relative_label(path), "label": path.name})
    return items


def _list_config_files(limit: int = 30) -> List[Dict[str, str]]:
    """
    扫描 outputs 下已有 playable_config.json。
    """
    outputs = ROOT / "outputs"
    if not outputs.exists():
        return []
    configs = sorted(
        outputs.rglob("playable_config.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return [
        {"path": _relative_label(path), "label": _relative_label(path.parent)}
        for path in configs[:limit]
    ]


def _list_workbench_providers() -> List[Dict[str, str]]:
    """
    列出工作台真正可用的文本模型。

    config/llm_providers.yaml 里会声明未来计划支持的 provider，但工作台是给人点的，
    不能把尚未实现 adapter 的选项展示出来，否则用户一选就会失败。
    """
    labels = {
        "minimax": "MiniMax",
        "doubao": "豆包",
        "kimi": "Kimi",
        "claude": "Claude",
    }
    items = []
    providers_dir = ROOT / "src" / "llm_providers"
    for name in list_providers():
        if not (providers_dir / f"{name}.py").exists():
            continue
        items.append({"path": name, "label": labels.get(name, name)})
    return items


def _client_brief_to_direction_text(client_brief: Dict[str, Any]) -> str:
    """
    把工作台表单里的甲方信息转成 Agent 可直接理解的创意约束。

    现阶段不动态生成 YAML 文件，先把甲方 brief 作为高优先级人工方向注入。
    这样不破坏 CLI / 历史输入 schema，同时能让创意 Agent 按真实甲方项目思考。
    """
    if not isinstance(client_brief, dict):
        return ""

    labels = [
        ("client_name", "甲方/项目"),
        ("product_category", "产品品类"),
        ("target_audience", "目标用户"),
        ("campaign_goal", "买量目标"),
        ("platforms", "投放平台"),
        ("must_include", "必须体现"),
        ("avoid", "避免方向"),
    ]
    lines = ["甲方项目 brief（高优先级约束）："]
    for key, label in labels:
        value = str(client_brief.get(key) or "").strip()
        if value:
            lines.append(f"- {label}：{value}")

    return "\n".join(lines) if len(lines) > 1 else ""


def _json_default(value: Any) -> str:
    """
    JSON 序列化 Path 等对象的兜底。
    """
    if isinstance(value, Path):
        return _relative_label(value)
    return str(value)


def _job_snapshot(job_id: str) -> Dict[str, Any]:
    """
    读取任务快照。
    """
    with JOBS_LOCK:
        job = dict(JOBS.get(job_id) or {})
    if not job:
        raise KeyError(f"找不到任务：{job_id}")
    return job


def _update_job(job_id: str, **updates: Any) -> None:
    """
    更新任务状态。
    """
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id].update(updates)
            JOBS[job_id]["updated_at"] = datetime.now().isoformat(timespec="seconds")


def _job_log_dir(job_id: str) -> Path:
    """
    返回工作台后台任务的持久化日志目录。
    """
    path = JOB_LOG_ROOT / job_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def _write_job_file(job_id: str, filename: str, content: str) -> Path:
    """
    把任务相关文本持久化到 outputs/workbench/_job_logs/<job_id>/ 下。
    """
    path = _job_log_dir(job_id) / filename
    path.write_text(content, encoding="utf-8")
    return path


def _derive_output_dir_from_payload(payload: Dict[str, Any]) -> Optional[Path]:
    """
    从 payload 里尽量推断任务关联的输出目录。

    - build-existing：一定能从 config_path 推到运行目录
    - run-full：运行前还不知道最终时间戳目录，返回 None
    """
    config_path = payload.get("config_path")
    if config_path:
        try:
            return _safe_output_config_path(str(config_path)).parent
        except Exception:
            return None
    return None


def _persist_job_failure(
    *,
    job_id: str,
    name: str,
    payload: Dict[str, Any],
    error_text: str,
    tb_text: str,
) -> Path:
    """
    将任务失败信息落盘，避免服务重启后内存态错误丢失。
    """
    created_at = datetime.now().isoformat(timespec="seconds")
    body = (
        f"任务名称：{name}\n"
        f"任务 ID：{job_id}\n"
        f"时间：{created_at}\n\n"
        f"错误信息：\n{error_text}\n\n"
        f"请求参数：\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default)}\n\n"
        f"Traceback：\n{tb_text}"
    )
    log_path = _write_job_file(job_id, "job_error.txt", body)

    output_dir = _derive_output_dir_from_payload(payload)
    if output_dir:
        try:
            (output_dir / "job_error.txt").write_text(body, encoding="utf-8")
        except Exception:
            pass

    return log_path


def _start_job(name: str, func, payload: Dict[str, Any]) -> str:
    """
    创建后台任务，立即返回 job_id，避免长请求拖断浏览器 fetch。

    如果已有任务正在运行，直接返回现有 job_id。
    工作台是单用户本地工具，用户刷新页面或重复点击时，更合理的行为是继续跟踪
    进行中的任务，而不是返回 500 让按钮看起来“没反应”。
    """
    job_id = uuid.uuid4().hex[:10]
    now = datetime.now().isoformat(timespec="seconds")
    with JOBS_LOCK:
        for existing in JOBS.values():
            if existing.get("status") == "running":
                existing["message"] = (
                    f"{existing.get('name')} 正在运行，已继续跟踪该任务..."
                )
                existing["updated_at"] = now
                return str(existing.get("id"))
        JOBS[job_id] = {
            "id": job_id,
            "name": name,
            "status": "running",
            "message": "任务已进入后台执行，请等待...",
            "created_at": now,
            "updated_at": now,
            "result": None,
            "error": None,
            "error_log_path": None,
        }

    def runner():
        try:
            _update_job(job_id, message=f"{name} 正在执行...")
            result = func(payload)
            _update_job(
                job_id,
                status="completed",
                message=f"{name} 已完成",
                result=result,
            )
        except Exception as exc:
            tb_text = traceback.format_exc()
            log_path = _persist_job_failure(
                job_id=job_id,
                name=name,
                payload=payload,
                error_text=str(exc),
                tb_text=tb_text,
            )
            _update_job(
                job_id,
                status="failed",
                message=f"{name} 失败",
                error=f"{exc}\n\n错误日志：{_relative_label(log_path)}",
                traceback=tb_text,
                error_log_path=_relative_label(log_path),
            )

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    return job_id


def _session_cost_snapshot() -> Dict[str, Any]:
    """
    读取本进程所有 LLM provider 实例的累计开销，给前端展示 session 级成本。

    MiniMaxProvider / DoubaoProvider 的 UsageStats 在 provider 实例上累计，
    而 registry._INSTANCE_CACHE 在同一进程内复用实例，所以这里拿到的就是
    workbench 启动以来的累计成本。

    超过 SESSION_BUDGET_USD 时，返回字段里带 warning，前端可以弹 toast。
    """
    instances = all_instances()
    total = 0.0
    breakdown: List[Dict[str, Any]] = []
    for name, prov in instances.items():
        u = prov.usage
        if u.calls == 0:
            continue
        total += u.cost_usd
        breakdown.append({
            "provider": name,
            "calls": u.calls,
            "input_tokens": u.input_tokens,
            "output_tokens": u.output_tokens,
            "cost_usd": round(u.cost_usd, 4),
        })
    warning = None
    if total > SESSION_BUDGET_USD:
        warning = (
            f"⚠️ 本会话累计 LLM 开销 ${total:.4f}，"
            f"已超过 session 预算上限 ${SESSION_BUDGET_USD:.2f}。"
            f"建议关闭 workbench 重启清零，或用 --use-fixtures 跳过 LLM。"
        )
    return {
        "total_cost_usd": round(total, 4),
        "budget_usd": SESSION_BUDGET_USD,
        "breakdown": breakdown,
        "warning": warning,
    }


def _asset_gallery_from_manifest(manifest_path: Path) -> Dict[str, Any]:
    """
    把素材 manifest 整理成工作台可展示的资产卡片。

    工作台面向策划/客户，不直接暴露完整 JSON 结构；这里保留验收最关心的信息：
    资产名称、用途、状态、文件类型、大小和可打开路径。
    """
    if not manifest_path.exists():
        return {"summary": {}, "items": []}

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assets_dir = manifest_path.parent
    items: List[Dict[str, Any]] = []
    for item in manifest.get("assets", []):
        if not isinstance(item, dict):
            continue
        output_file = item.get("output_file")
        preview_file = item.get("preview_file")
        file_path = (assets_dir / output_file).resolve() if output_file else None
        preview_path = (assets_dir / preview_file).resolve() if preview_file else None
        exists = bool(file_path and file_path.exists())
        preview_exists = bool(preview_path and preview_path.exists())
        suffix = file_path.suffix.lower() if file_path else ""
        preview_suffix = preview_path.suffix.lower() if preview_path else ""
        items.append({
            "asset_id": item.get("asset_id") or "UNKNOWN",
            "asset_role": item.get("asset_role") or "未分类",
            "asset_type": item.get("asset_type") or "unknown",
            "source": item.get("source") or "unknown",
            "status": item.get("status") or "unknown",
            "description": item.get("description") or "",
            "actual_size_kb": item.get("actual_size_kb"),
            "output_file": output_file,
            "path": _relative_label(file_path) if exists and file_path else None,
            "preview_path": _relative_label(preview_path) if preview_exists and preview_path else None,
            "exists": exists,
            "previewable": (
                (preview_exists and preview_suffix in {".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif"})
                or (exists and suffix in {".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif"})
            ),
            "is_3d": exists and suffix in {".glb", ".gltf"},
            "candidates": item.get("candidates") if isinstance(item.get("candidates"), list) else [],
            "selected_candidate_id": item.get("selected_candidate_id"),
        })

    return {
        "summary": manifest.get("summary") or {},
        "items": items,
    }


def asset_gallery_from_config_path(config_path: Path) -> Dict[str, Any]:
    """
    从 playable_config.json 所在项目目录读取素材验收数据。
    """
    manifest_path = config_path.parent / "assets" / "manifest.json"
    if not manifest_path.exists():
        return {
            "summary": {},
            "items": [],
            "message": f"该项目还没有素材清单：{_relative_label(manifest_path)}",
        }
    gallery = _asset_gallery_from_manifest(manifest_path)
    gallery["message"] = "ok"
    gallery["manifest_path"] = _relative_label(manifest_path)
    return gallery


def _asset_acceptance_label(item: Dict[str, Any]) -> str:
    """
    面向验收报告的人类可读状态。
    """
    status = str(item.get("status") or "")
    if not item.get("exists") or status.startswith("missing_") or status.startswith("pending_"):
        return "待处理"
    if "generated_placeholder" in status:
        return "需替换 mock"
    if status == "selected_candidate":
        return "已选候选"
    return "可交付"


def asset_acceptance_report_from_config_path(config_path: Path) -> Dict[str, Any]:
    """
    生成项目资产验收 Markdown 报告，并写入项目目录。
    """
    gallery = asset_gallery_from_config_path(config_path)
    items = gallery.get("items") or []
    output_dir = config_path.parent
    report_path = output_dir / "asset_acceptance_report.md"
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total = len(items)
    mock_count = sum(1 for item in items if _asset_acceptance_label(item) == "需替换 mock")
    pending_count = sum(1 for item in items if _asset_acceptance_label(item) == "待处理")
    model_count = sum(1 for item in items if item.get("is_3d"))
    preview_count = sum(1 for item in items if item.get("previewable"))

    lines = [
        "# 资产验收清单",
        "",
        f"- 项目目录：`{_relative_label(output_dir)}`",
        f"- 生成时间：{generated_at}",
        f"- 素材清单：`{gallery.get('manifest_path') or '未生成'}`",
        "",
        "## 验收概览",
        "",
        f"- 全部资产：{total}",
        f"- 可直接预览：{preview_count}",
        f"- 3D 模型：{model_count}",
        f"- 需替换 mock：{mock_count}",
        f"- 待处理：{pending_count}",
        "",
        "## 结论",
        "",
    ]
    if pending_count:
        lines.append("当前仍有待处理素材，建议先补齐后再进行客户演示。")
    elif mock_count:
        lines.append("当前 playable 可用于玩法和结构验收，但本地 mock 素材需要在正式交付前替换为客户认可的美术资产。")
    else:
        lines.append("当前素材均来自预设或复用资产，可进入下一轮客户预览。")

    lines.extend([
        "",
        "## 明细",
        "",
        "| 资产 | 用途 | 类型 | 验收状态 | 文件 | 预览 | 备注 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ])
    for item in items:
        label = _asset_acceptance_label(item)
        note = "正式交付前替换" if label == "需替换 mock" else ("需要补齐" if label == "待处理" else "可继续使用")
        lines.append(
            "| "
            + " | ".join(
                [
                    str(item.get("asset_id") or "UNKNOWN"),
                    str(item.get("asset_role") or "未分类"),
                    str(item.get("asset_type") or "unknown"),
                    label,
                    f"`{item.get('path') or item.get('output_file') or '-'}`",
                    f"`{item.get('preview_path') or '-'}`",
                    note,
                ]
            )
            + " |"
        )

    content = "\n".join(lines) + "\n"
    report_path.write_text(content, encoding="utf-8")
    return {
        "path": _relative_label(report_path),
        "content": content,
        "summary": {
            "total_assets": total,
            "previewable_assets": preview_count,
            "model_assets": model_count,
            "mock_assets": mock_count,
            "pending_assets": pending_count,
        },
    }


def _fallback_template_for_workbench(config_data: Dict[str, Any], available_templates: List[str]) -> Optional[str]:
    """
    工作台面向策划/客户使用，不能因为 LLM 选了未落地模板就中断。

    当前可稳定交付的模板有测评、拖拽和等距 3D 农场三类：
    - 测评 / 人格 / 命理 / 多题结果 → TPL_QUIZ_HTML
    - 农场 / 动物 / 机器 / 低模经营 → TPL_3D_ISO_FARM
    - 其他互动玩法 → TPL_DRAG 作为通用可玩兜底
    """
    text = json.dumps(config_data, ensure_ascii=False)
    quiz_keywords = ("测评", "人格", "命格", "MBTI", "星座", "塔罗", "占卜", "题", "结果")
    farm_3d_keywords = ("3D", "三维", "等距", "低模", "农场", "动物", "小鸡", "机器", "经营", "牧场")
    if "TPL_QUIZ_HTML" in available_templates and any(k in text for k in quiz_keywords):
        return "TPL_QUIZ_HTML"
    if "TPL_3D_ISO_FARM" in available_templates and any(k in text for k in farm_3d_keywords):
        return "TPL_3D_ISO_FARM"
    if "TPL_DRAG" in available_templates:
        return "TPL_DRAG"
    if "TPL_3D_ISO_FARM" in available_templates:
        return "TPL_3D_ISO_FARM"
    if "TPL_QUIZ_HTML" in available_templates:
        return "TPL_QUIZ_HTML"
    return None


def _ensure_workbench_buildable_config(config_path: Path) -> Path:
    """
    确保工作台拿到的 config 能进入已实现模板构建。

    LLM 的 spec_agent 可能仍输出路线图里存在、但代码尚未实现的模板（如 TPL_TAP）。
    对 CLI 来说报错可以接受；对工作台来说，应自动降级到已实现模板，保证先有可预览交付物。
    """
    config_data = json.loads(config_path.read_text(encoding="utf-8"))
    template_id = str(config_data.get("template_id") or "")
    available_templates = list_available_templates()
    if template_id in available_templates:
        return config_path

    fallback = _fallback_template_for_workbench(config_data, available_templates)
    if not fallback:
        raise RuntimeError("当前没有可用于生成试玩页面的模板，请先实现至少一个页面模板。")

    backup_path = config_path.with_name(f"{config_path.stem}.original_{template_id or 'UNKNOWN'}.json")
    if not backup_path.exists():
        backup_path.write_text(
            json.dumps(config_data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    config_data["original_template_id"] = template_id
    config_data["template_id"] = fallback
    config_data["template_reason"] = (
        f"工作台自动改用已落地模板 {fallback}；原模板 {template_id or '未声明'} 尚未实现。"
    )
    config_path.write_text(
        json.dumps(config_data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"⚠️ 工作台模板兜底：{template_id or '未声明'} → {fallback}")
    return config_path


def _result_payload(
    *,
    output_dir: Path,
    config_path: Path,
    creative_yaml_path: Optional[Path],
    build_result: Dict[str, Any],
) -> Dict[str, Any]:
    """
    把 pipeline 结果整理成前端友好的结构。
    """
    build = build_result["build"]
    assets = build_result["assets"]
    generation = build_result["generation"]
    assets_manifest_path = Path(assets["manifest_path"])
    embedded = build.get("assets_summary", {}).get("embedded_assets", 0)
    return {
        "paths": {
            "output_dir": _relative_label(output_dir),
            "creative_yaml": _relative_label(creative_yaml_path) if creative_yaml_path and creative_yaml_path.exists() else None,
            "config": _relative_label(config_path),
            "assets_manifest": _relative_label(assets_manifest_path),
            "generation_results": _relative_label(generation["results_path"]),
            "playable_html": _relative_label(build["html_path"]),
        },
        "summary": {
            "template_id": build.get("template_id"),
            "size_kb": build.get("size_kb"),
            "embedded_assets": embedded,
            "generated_placeholder_2d": generation.get("summary", {}).get("generated_placeholder_2d", 0),
            "generated_placeholder_3d": generation.get("summary", {}).get("generated_placeholder_3d", 0),
            "skipped_generation": generation.get("summary", {}).get("skipped", 0),
        },
        "asset_gallery": _asset_gallery_from_manifest(assets_manifest_path),
        "session_cost": _session_cost_snapshot(),
    }


def run_full_from_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    从产品画像开始运行 Stage A，再构建 playable。
    """
    input_path = _safe_input_path(str(payload.get("input_path") or ""))
    proposal_id = str(payload.get("proposal_id") or "P001").strip() or "P001"
    creative_direction = str(payload.get("creative_direction") or "").strip()
    client_direction = _client_brief_to_direction_text(payload.get("client_brief") or {})
    creative_direction = "\n".join(
        part for part in (client_direction, creative_direction) if part
    ) or None
    use_fixtures = bool(payload.get("use_fixtures", True))
    provider = str(payload.get("provider") or "").strip() or None
    if provider:
        available = [item["path"] for item in _list_workbench_providers()]
        if provider not in available:
            raise ValueError(f"该文本模型暂不可用：{provider}。可用：{available}")

    if provider:
        set_global_override(provider)
    try:
        stage_a = run_pipeline(
            input_brief_path=input_path,
            selected_id=proposal_id,
            skip_preview=True,
            base_output_dir=ROOT / "outputs" / "workbench",
            creative_direction_text=creative_direction,
        )
    finally:
        if provider:
            set_global_override(None)
    out_dir = Path(stage_a["output_dir"])
    config_path = out_dir / "playable_config.json"
    creative_yaml_path = out_dir / "creative_proposals.yaml"
    spec_result = stage_a.get("spec") or {}
    split_info = spec_result.get("split_info") or {}
    if not config_path.exists():
        parse_error = split_info.get("parse_error")
        debug_path = spec_result.get("config_debug_path")
        detail = f"❌ 找不到 playable_config.json：{config_path}"
        if parse_error:
            detail += f"\n\n上游原因：{parse_error}"
        if debug_path:
            detail += f"\n\n原始配置片段：{_relative_label(debug_path)}"
        raise FileNotFoundError(detail)
    config_path = _ensure_workbench_buildable_config(config_path)
    build_result = build_full_playable(
        str(config_path),
        creative_yaml_path=str(creative_yaml_path) if creative_yaml_path.exists() else None,
        output_dir=str(out_dir),
        input_snapshot_path=str(out_dir / "input_snapshot.yaml"),
        use_fixtures=use_fixtures,
    )
    return _result_payload(
        output_dir=out_dir,
        config_path=config_path,
        creative_yaml_path=creative_yaml_path,
        build_result=build_result,
    )


def build_existing_from_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    从已有 playable_config.json 直接运行一键构建。
    """
    config_path = _safe_output_config_path(str(payload.get("config_path") or ""))
    use_fixtures = bool(payload.get("use_fixtures", True))
    out_dir = config_path.parent
    creative_yaml_path = out_dir / "creative_proposals.yaml"
    config_path = _ensure_workbench_buildable_config(config_path)
    build_result = build_full_playable(
        str(config_path),
        creative_yaml_path=str(creative_yaml_path) if creative_yaml_path.exists() else None,
        output_dir=str(out_dir),
        use_fixtures=use_fixtures,
    )
    return _result_payload(
        output_dir=out_dir,
        config_path=config_path,
        creative_yaml_path=creative_yaml_path,
        build_result=build_result,
    )


class WorkbenchHandler(BaseHTTPRequestHandler):
    """
    本地工作台 HTTP Handler。
    """

    server_version = "PlayMakerWorkbench/0.1"

    def log_message(self, fmt, *args):
        """
        保持终端日志简洁。
        """
        print(f"[workbench] {self.address_string()} - {fmt % args}")

    def _send_bytes(self, data: bytes, *, status: int = 200, content_type: str = "application/octet-stream") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, data: Dict[str, Any], *, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False, default=_json_default).encode("utf-8")
        self._send_bytes(body, status=status, content_type="application/json; charset=utf-8")

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw else {}

    def _handle_error(self, exc: Exception) -> None:
        self._send_json({"ok": False, "error": str(exc)}, status=500)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/":
                self._send_bytes(WORKBENCH_HTML.encode("utf-8"), content_type="text/html; charset=utf-8")
            elif parsed.path == "/api/state":
                providers = _list_workbench_providers()
                provider_names = [item["path"] for item in providers]
                default_provider = "doubao" if "doubao" in provider_names else (provider_names[0] if provider_names else "")
                self._send_json(
                    {
                        "ok": True,
                        "inputs": _list_input_files(),
                        "configs": _list_config_files(),
                        "providers": providers,
                        "default_provider": default_provider,
                    }
                )
            elif parsed.path == "/api/creative-library":
                self._send_json(
                    {
                        "ok": True,
                        "library": summarize_creative_library(),
                    }
                )
            elif parsed.path == "/api/assets":
                query = parse_qs(parsed.query)
                config_path = _safe_output_config_path(query.get("config_path", [""])[0])
                self._send_json(
                    {
                        "ok": True,
                        "asset_gallery": asset_gallery_from_config_path(config_path),
                    }
                )
            elif parsed.path == "/api/assets-report":
                query = parse_qs(parsed.query)
                config_path = _safe_output_config_path(query.get("config_path", [""])[0])
                self._send_json(
                    {
                        "ok": True,
                        "report": asset_acceptance_report_from_config_path(config_path),
                    }
                )
            elif parsed.path == "/api/job":
                query = parse_qs(parsed.query)
                job_id = query.get("id", [""])[0]
                self._send_json({"ok": True, "job": _job_snapshot(job_id)})
            elif parsed.path == "/api/file":
                query = parse_qs(parsed.query)
                path = _safe_view_path(query.get("path", [""])[0])
                text = path.read_text(encoding="utf-8", errors="replace")
                self._send_json({"ok": True, "path": _relative_label(path), "content": text})
            elif parsed.path == "/view":
                query = parse_qs(parsed.query)
                path = _safe_view_path(query.get("path", [""])[0])
                mime = mimetypes.guess_type(str(path))[0] or "text/plain"
                self._send_bytes(path.read_bytes(), content_type=f"{mime}; charset=utf-8")
            else:
                self._send_json({"ok": False, "error": "Not Found"}, status=HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self._handle_error(exc)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            payload = self._read_json()
            if parsed.path == "/api/run-full":
                if self.headers.get("X-Workbench-Async") != "1":
                    self._send_json(
                        {
                            "ok": False,
                            "error": "工作台页面脚本已更新，请强制刷新页面后重试（Mac: Cmd+Shift+R）。",
                        },
                        status=409,
                    )
                    return
                job_id = _start_job("完整流程", run_full_from_payload, payload)
                self._send_json({"ok": True, "job_id": job_id}, status=202)
            elif parsed.path == "/api/build-existing":
                if self.headers.get("X-Workbench-Async") != "1":
                    self._send_json(
                        {
                            "ok": False,
                            "error": "工作台页面脚本已更新，请强制刷新页面后重试（Mac: Cmd+Shift+R）。",
                        },
                        status=409,
                    )
                    return
                job_id = _start_job("重建 playable", build_existing_from_payload, payload)
                self._send_json({"ok": True, "job_id": job_id}, status=202)
            elif parsed.path == "/api/assets/generate-candidates":
                config_path = _safe_output_config_path(str(payload.get("config_path") or ""))
                asset_id = str(payload.get("asset_id") or "").strip()
                provider = str(payload.get("provider") or "local_mock").strip() or "local_mock"
                count = int(payload.get("count") or 3)
                result = generate_candidates_for_asset(
                    str(config_path.parent / "assets" / "manifest.json"),
                    asset_id,
                    provider_name=provider,
                    count=count,
                )
                self._send_json(
                    {
                        "ok": True,
                        "result": result,
                        "asset_gallery": asset_gallery_from_config_path(config_path),
                    }
                )
            elif parsed.path == "/api/assets/select-candidate":
                config_path = _safe_output_config_path(str(payload.get("config_path") or ""))
                asset_id = str(payload.get("asset_id") or "").strip()
                candidate_id = str(payload.get("candidate_id") or "").strip()
                result = select_candidate_for_asset(
                    str(config_path.parent / "assets" / "manifest.json"),
                    asset_id,
                    candidate_id,
                )
                self._send_json(
                    {
                        "ok": True,
                        "result": result,
                        "asset_gallery": asset_gallery_from_config_path(config_path),
                    }
                )
            else:
                self._send_json({"ok": False, "error": "Not Found"}, status=HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self._handle_error(exc)


def run_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    """
    启动本地工作台服务。
    """
    httpd = ThreadingHTTPServer((host, port), WorkbenchHandler)
    print("=" * 60)
    print("🎛️  PlayMaker Workbench 已启动")
    print("=" * 60)
    print(f"   URL: http://{host}:{port}")
    print("   按 Ctrl+C 停止")
    print("=" * 60)
    httpd.serve_forever()
    return httpd


def _parse_args():
    parser = argparse.ArgumentParser(description="PlayMaker 本地工作台")
    parser.add_argument("--host", default=DEFAULT_HOST, help="监听地址，默认 127.0.0.1")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="监听端口，默认 8765")
    parser.add_argument(
        "--session-budget",
        type=float,
        default=None,
        help=f"本次 workbench 会话累计 LLM 开销上限（USD），超过会在 API 返回里 warn；默认 {SESSION_BUDGET_USD}",
    )
    parser.add_argument(
        "--allow-public-host",
        action="store_true",
        help="允许监听非 127.0.0.1 地址。默认禁用（工作台定位为本地调试工具，暴露到公网会泄漏 outputs/ 和 inputs/）",
    )
    return parser.parse_args()


# 本地回环地址白名单。只有这些地址才会被认为是"安全的本地监听"。
_LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1", ""}


def _assert_local_host(host: str, allow_public: bool) -> None:
    """
    防呆：禁止误把工作台暴露到公网。
    workbench 会把 outputs/ inputs/ docs/ 的文件内容 API 明文返回，无鉴权，
    监听 0.0.0.0 等于把本地数据对全局网络敞开。
    如果用户真的知道自己在做什么，加 --allow-public-host 跳过。
    """
    if host in _LOCAL_HOSTS or allow_public:
        return
    raise SystemExit(
        "\n❌ 拒绝启动：工作台只应监听本地回环地址。\n"
        f"   当前 --host={host!r}，这会把 outputs/、inputs/、docs/ 的文件内容\n"
        "   通过无鉴权 HTTP 接口暴露给网络上的任何访问者。\n\n"
        "   正确做法：\n"
        "     - 本地调试：去掉 --host 或使用 --host 127.0.0.1\n"
        "     - 远程协作：用 SSH 端口转发（ssh -L 8765:127.0.0.1:8765 <host>）\n"
        "     - 你确实知道自己在做什么：加 --allow-public-host 显式跳过\n"
    )


def main():
    args = _parse_args()
    _assert_local_host(args.host, args.allow_public_host)
    if args.session_budget is not None and args.session_budget > 0:
        # 通过 CLI 覆盖模块级阈值。因为 workbench 是常驻单进程，改模块常量足够。
        global SESSION_BUDGET_USD
        SESSION_BUDGET_USD = args.session_budget
        print(f"⚙️  本次 session 预算上限设为 ${SESSION_BUDGET_USD:.2f}")
    try:
        run_server(host=args.host, port=args.port)
    except KeyboardInterrupt:
        print("\n工作台已停止")
        sys.exit(0)


if __name__ == "__main__":
    main()
