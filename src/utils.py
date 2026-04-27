# 工具函数：文件读写、时间戳生成、YAML 加载等

from datetime import datetime
from pathlib import Path
import yaml


def make_timestamp_dir(base_dir="outputs"):
    """
    在 base_dir 下创建一个以 YYYYMMDD_HHMMSS 命名的子目录并返回 Path 对象。
    一次运行的所有产出都归档到这个目录下。
    """
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path(base_dir) / ts
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def load_yaml(path):
    """
    读取并解析 YAML 文件。遇到不存在或语法错误都给出清晰的中文错误提示。
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"❌ 找不到文件：{p}")
    try:
        with p.open(encoding="utf-8") as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ValueError(f"❌ YAML 格式错误：{p}\n{e}")


# ============================================================
# 产品画像 Schema 归一化（PRD v1.0 对齐 · 2026-04-20）
# ============================================================
# 背景：MVP v0.1 的字段命名和 PRD 5.3 不一致，为了让历史 YAML 和
# 新 YAML 都能跑通，在 load 之后统一走一层兼容层。
#
# TODO(2026-Q3): 等所有 input 都迁到新 schema 后移除本兼容层。
# ============================================================

# 旧字段 → 新字段的直接映射
_LEGACY_FIELD_MAP = {
    "emotion_selling_points": "emotion_tone",
    "art_style_preference": "style_preference",
    "forbidden_elements": "prohibited_elements",
    "notes": "additional_notes",
}

# target_audience 内部字段映射
_LEGACY_AUDIENCE_FIELD_MAP = {
    "player_mindset_tags": "tags",
}


def _derive_size_tier(raw):
    """
    从旧的 package_size_limit_mb + allow_premium_size 推导出 PRD 定义的 size_tier 枚举。

    规则：
        - allow_premium_size=True 或 limit>5 → premium_8mb
        - 其它 → standard_5mb
    """
    if "size_tier" in raw:  # 已经是新字段，直接用
        return raw["size_tier"]

    limit = raw.get("package_size_limit_mb", 5)
    allow_premium = raw.get("allow_premium_size", False)
    if allow_premium or (isinstance(limit, (int, float)) and limit > 5):
        return "premium_8mb"
    return "standard_5mb"


def normalize_product_brief(raw):
    """
    把任意版本的产品画像 dict 归一化为 PRD 5.3 定义的新 schema。

    - 旧字段自动映射到新字段名
    - size_tier 从旧的数值 + 布尔推导出来
    - 已是新 schema 的 YAML 原样通过

    参数：
        raw (dict): 从 YAML 读出来的原始产品画像

    返回值：
        dict: 归一化后的 brief（字段名按 PRD 5.3）
    """
    if not isinstance(raw, dict):
        return raw

    brief = dict(raw)  # 浅拷贝，避免原地改

    # 1) 顶层字段映射
    for old, new in _LEGACY_FIELD_MAP.items():
        if old in brief and new not in brief:
            brief[new] = brief.pop(old)

    # 2) target_audience 内部字段映射
    audience = brief.get("target_audience")
    if isinstance(audience, dict):
        audience = dict(audience)
        for old, new in _LEGACY_AUDIENCE_FIELD_MAP.items():
            if old in audience and new not in audience:
                audience[new] = audience.pop(old)
        brief["target_audience"] = audience

    # 3) size_tier 推导
    brief["size_tier"] = _derive_size_tier(brief)
    # 清理掉旧字段（不删会让下游的 dump 又把它们带出来）
    brief.pop("package_size_limit_mb", None)
    brief.pop("allow_premium_size", None)

    # 4) 兜底：确保 PRD 5.3 里要求的可选字段即便缺失也存在 key
    brief.setdefault("prohibited_elements", [])
    brief.setdefault("additional_notes", "")

    return brief


def dump_yaml(data, path):
    """
    把 dict 写成 YAML 文件，UTF-8、保持 key 顺序、中文不转义。
    """
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, sort_keys=False, default_flow_style=False)
    return p
