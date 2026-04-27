# 最小 2D 占位素材生成器（Stage B10）
#
# 目标：
#   - 读取 assets/generation_tasks.json
#   - 对 generate_2d 任务生成 SVG 占位图
#   - 回写 assets/manifest.json
#   - 输出 assets/generation_results.json

import html
import json
import struct
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def _hex_color(value: Any, fallback: str) -> str:
    """
    取一个合法的 #RRGGBB 颜色；不合法则返回 fallback。
    """
    text = str(value or "").strip()
    if len(text) == 7 and text.startswith("#"):
        return text
    return fallback


def _svg_target_path(assets_dir: Path, target_file: Optional[str], asset_id: str) -> Path:
    """
    把任务里的 target_file 转成实际 SVG 输出路径。
    """
    if target_file:
        rel = Path(target_file)
        rel = rel.with_suffix(".svg")
    else:
        rel = Path("images") / f"{asset_id.lower()}.svg"
    return assets_dir / rel


def _glb_target_path(assets_dir: Path, target_file: Optional[str], asset_id: str) -> Path:
    """
    把任务里的 target_file 转成实际 GLB 输出路径。
    """
    if target_file:
        rel = Path(target_file).with_suffix(".glb")
    else:
        rel = Path("models") / f"{asset_id.lower()}.glb"
    return assets_dir / rel


def _preview_target_path(assets_dir: Path, asset_id: str) -> Path:
    """
    3D GLB 配套缩略图输出路径。
    """
    return assets_dir / "previews" / f"{str(asset_id or 'asset').lower()}_preview.svg"


def _wrap_text(text: str, max_len: int = 32) -> List[str]:
    """
    粗略拆分 SVG 文案，避免一行过长。
    """
    text = str(text or "").strip()
    if not text:
        return ["No description"]
    lines = []
    while text:
        lines.append(text[:max_len])
        text = text[max_len:]
    return lines[:3]


def _palette_from_task(task: Dict[str, Any]) -> Dict[str, str]:
    """
    从任务中抽取一组稳定配色。默认使用温暖的广告 mock 色，不再用醒目的工程紫。
    """
    brand_colors = task.get("brand_colors") or []
    if not isinstance(brand_colors, list):
        brand_colors = []
    primary = _hex_color(brand_colors[0] if len(brand_colors) > 0 else None, "#E86F2A")
    secondary = _hex_color(brand_colors[1] if len(brand_colors) > 1 else None, "#F7E8CF")
    accent = _hex_color(brand_colors[2] if len(brand_colors) > 2 else None, "#1F7A66")
    return {
        "primary": primary,
        "secondary": secondary,
        "accent": accent,
        "ink": "#23221F",
        "muted": "#746C61",
        "paper": "#FFFDF8",
    }


def _role_layout(asset_role: str, asset_type: str) -> Dict[str, str]:
    """
    根据素材角色选择 mock 视觉类型。
    """
    role = str(asset_role or "").lower()
    asset_type = str(asset_type or "").lower()
    if "background" in role:
        return {"title": "SCENE BACKDROP", "icon": "BG", "shape": "landscape"}
    if "button" in role or "cta" in role:
        return {"title": "CALL TO ACTION", "icon": "GO", "shape": "button"}
    if "card" in role or "question" in role or "result" in role or asset_type == "ui_element":
        return {"title": "INTERFACE CARD", "icon": "UI", "shape": "card"}
    if "drag" in role or "object" in role or "item" in role:
        return {"title": "DRAG ITEM", "icon": "DR", "shape": "token"}
    return {"title": "PLAYABLE ASSET", "icon": "AD", "shape": "card"}


def render_placeholder_svg(task: Dict[str, Any]) -> str:
    """
    渲染一个可预览的 SVG mock 素材。

    这仍是本地占位生成器，不替代真正美术生产；但视觉上应接近提案稿，
    不能像工程占位图，避免拖低工作台给策划/客户演示时的可信度。
    """
    asset_id = html.escape(str(task.get("asset_id") or "ASSET"))
    asset_type = html.escape(str(task.get("asset_type") or "2d_image"))
    asset_role = html.escape(str(task.get("asset_role") or task.get("role") or "asset"))
    style_hint = html.escape(str(task.get("style_hint") or "campaign style"))
    description = str(task.get("description") or "")
    palette = _palette_from_task(task)
    layout = _role_layout(str(task.get("asset_role") or ""), str(task.get("asset_type") or ""))
    desc_lines = _wrap_text(description, max_len=28)
    desc_svg = "\n".join(
        f'<text x="70" y="{330 + idx * 32}" class="desc">{html.escape(line)}</text>'
        for idx, line in enumerate(desc_lines)
    )
    decorative_shape = {
        "landscape": f'''
  <path d="M48 330 C130 260 190 278 252 220 C318 158 386 206 464 142 L464 454 L48 454 Z" fill="{palette["primary"]}" opacity="0.20"/>
  <path d="M48 374 C132 326 196 342 268 292 C334 246 402 274 464 224 L464 454 L48 454 Z" fill="{palette["accent"]}" opacity="0.22"/>
  <circle cx="392" cy="116" r="46" fill="{palette["secondary"]}" opacity="0.82"/>
''',
        "button": f'''
  <rect x="86" y="206" width="340" height="112" rx="56" fill="{palette["primary"]}" filter="url(#softShadow)"/>
  <text x="166" y="277" class="buttonText">立即体验</text>
  <circle cx="370" cy="262" r="26" fill="#FFFFFF" opacity="0.28"/>
''',
        "token": f'''
  <rect x="150" y="170" width="212" height="212" rx="58" fill="{palette["paper"]}" filter="url(#softShadow)"/>
  <circle cx="256" cy="276" r="70" fill="{palette["primary"]}" opacity="0.92"/>
  <text x="222" y="296" class="tokenText">{html.escape(layout["icon"])}</text>
''',
        "card": f'''
  <rect x="62" y="146" width="388" height="246" rx="34" fill="{palette["paper"]}" filter="url(#softShadow)"/>
  <rect x="88" y="180" width="336" height="58" rx="22" fill="{palette["primary"]}" opacity="0.12"/>
  <rect x="88" y="260" width="150" height="54" rx="20" fill="{palette["primary"]}" opacity="0.18"/>
  <rect x="274" y="260" width="150" height="54" rx="20" fill="{palette["accent"]}" opacity="0.16"/>
''',
    }.get(layout["shape"], "")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{palette["secondary"]}"/>
      <stop offset="58%" stop-color="#FFFDF8"/>
      <stop offset="100%" stop-color="{palette["paper"]}"/>
    </linearGradient>
    <filter id="softShadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="18" stdDeviation="18" flood-color="#34251A" flood-opacity="0.18"/>
    </filter>
    <style>
      .eyebrow {{ font-family: "Avenir Next", "PingFang SC", sans-serif; fill: {palette["primary"]}; font-size: 15px; font-weight: 800; letter-spacing: 2.5px; }}
      .label {{ font-family: Georgia, "Times New Roman", serif; fill: {palette["ink"]}; font-size: 32px; font-weight: 700; }}
      .meta {{ font-family: "Avenir Next", "PingFang SC", sans-serif; fill: {palette["muted"]}; font-size: 15px; font-weight: 600; }}
      .desc {{ font-family: "Avenir Next", "PingFang SC", sans-serif; fill: {palette["ink"]}; font-size: 18px; font-weight: 650; }}
      .chip {{ font-family: "Avenir Next", "PingFang SC", sans-serif; fill: #ffffff; font-size: 13px; font-weight: 800; letter-spacing: 1.5px; }}
      .buttonText {{ font-family: "PingFang SC", sans-serif; fill: #ffffff; font-size: 34px; font-weight: 900; }}
      .tokenText {{ font-family: Georgia, serif; fill: #ffffff; font-size: 42px; font-weight: 900; }}
    </style>
  </defs>
  <rect width="512" height="512" rx="52" fill="url(#bg)"/>
  <circle cx="428" cy="78" r="96" fill="#FFFFFF" opacity="0.72"/>
  <circle cx="60" cy="436" r="118" fill="{palette["primary"]}" opacity="0.08"/>
  <path d="M0 92 C118 34 208 132 338 72 C416 36 472 40 512 66 L512 0 L0 0 Z" fill="{palette["primary"]}" opacity="0.11"/>
  {decorative_shape}
  <text x="54" y="72" class="eyebrow">{html.escape(layout["title"])}</text>
  <text x="54" y="112" class="label">{asset_id}</text>
  <text x="54" y="139" class="meta">{asset_role} · {asset_type}</text>
  <text x="70" y="300" class="meta">style: {style_hint}</text>
  {desc_svg}
  <rect x="320" y="448" width="138" height="34" rx="17" fill="{palette["accent"]}" opacity="0.86"/>
  <text x="342" y="471" class="chip">MOCK ASSET</text>
</svg>
'''


def _box_primitive(
    *,
    name: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    color: Tuple[float, float, float, float],
) -> Dict[str, Any]:
    """
    构造一个低模盒子 primitive。
    """
    cx, cy, cz = center
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    positions = [
        (cx - sx, cy - sy, cz - sz),
        (cx + sx, cy - sy, cz - sz),
        (cx + sx, cy + sy, cz - sz),
        (cx - sx, cy + sy, cz - sz),
        (cx - sx, cy - sy, cz + sz),
        (cx + sx, cy - sy, cz + sz),
        (cx + sx, cy + sy, cz + sz),
        (cx - sx, cy + sy, cz + sz),
    ]
    indices = [
        0, 1, 2, 0, 2, 3,
        4, 6, 5, 4, 7, 6,
        0, 4, 5, 0, 5, 1,
        1, 5, 6, 1, 6, 2,
        2, 6, 7, 2, 7, 3,
        3, 7, 4, 3, 4, 0,
    ]
    return {"name": name, "positions": positions, "indices": indices, "color": color}


def _farm_primitives_for_task(task: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    根据 3D 资产角色生成一组可识别的低模 primitive。

    这些 GLB 仍是程序化 mock，但比单三角形更接近“低模资产库”的形态：
    - animal_actor: 小鸡
    - machine_prop: 农场机器
    - fence_prop: 木栅栏
    - player_avatar: 农场主
    - environment_ground: 草地底座
    """
    role = str(task.get("asset_role") or "").lower()
    desc = str(task.get("description") or "").lower()
    primitives: List[Dict[str, Any]] = []

    yellow = (1.0, 0.86, 0.38, 1.0)
    red = (0.88, 0.15, 0.10, 1.0)
    orange = (1.0, 0.48, 0.12, 1.0)
    green = (0.42, 0.76, 0.22, 1.0)
    dark = (0.10, 0.14, 0.18, 1.0)
    wood = (0.72, 0.40, 0.14, 1.0)
    blue = (0.14, 0.62, 0.92, 1.0)
    skin = (0.90, 0.58, 0.42, 1.0)
    machine_red = (0.93, 0.26, 0.18, 1.0)
    metal = (0.70, 0.78, 0.72, 1.0)

    if "animal" in role or "chicken" in desc or "小鸡" in desc:
        primitives.extend([
            _box_primitive(name="body", center=(0, 0, 0.35), size=(0.72, 0.50, 0.55), color=yellow),
            _box_primitive(name="head", center=(0.34, 0, 0.72), size=(0.34, 0.34, 0.34), color=yellow),
            _box_primitive(name="comb", center=(0.36, 0, 0.98), size=(0.22, 0.18, 0.18), color=red),
            _box_primitive(name="beak", center=(0.57, 0, 0.72), size=(0.18, 0.14, 0.12), color=orange),
            _box_primitive(name="left_foot", center=(-0.18, -0.15, 0.02), size=(0.22, 0.10, 0.08), color=orange),
            _box_primitive(name="right_foot", center=(-0.18, 0.15, 0.02), size=(0.22, 0.10, 0.08), color=orange),
        ])
    elif "machine" in role or "机器" in desc:
        primitives.extend([
            _box_primitive(name="base", center=(0, 0, 0.34), size=(1.35, 0.90, 0.68), color=machine_red),
            _box_primitive(name="top_tank", center=(0.32, 0, 0.92), size=(0.62, 0.82, 0.46), color=machine_red),
            _box_primitive(name="window", center=(-0.24, -0.01, 0.74), size=(0.52, 0.74, 0.12), color=dark),
            _box_primitive(name="rim", center=(-0.24, -0.01, 0.83), size=(0.68, 0.90, 0.12), color=metal),
            _box_primitive(name="pipe", center=(0.86, 0, 0.44), size=(0.72, 0.22, 0.22), color=(0.22, 0.32, 0.46, 1.0)),
        ])
    elif "fence" in role or "栅栏" in desc:
        primitives.extend([
            _box_primitive(name="rail_top", center=(0, 0, 0.72), size=(1.80, 0.16, 0.14), color=wood),
            _box_primitive(name="rail_mid", center=(0, 0, 0.42), size=(1.80, 0.14, 0.12), color=wood),
            _box_primitive(name="post_left", center=(-0.75, 0, 0.42), size=(0.18, 0.22, 0.84), color=wood),
            _box_primitive(name="post_mid", center=(0, 0, 0.42), size=(0.16, 0.20, 0.78), color=wood),
            _box_primitive(name="post_right", center=(0.75, 0, 0.42), size=(0.18, 0.22, 0.84), color=wood),
        ])
    elif "player" in role or "avatar" in role or "农场主" in desc:
        primitives.extend([
            _box_primitive(name="head", center=(0, 0, 1.28), size=(0.34, 0.34, 0.34), color=skin),
            _box_primitive(name="hair", center=(0, 0, 1.50), size=(0.38, 0.36, 0.14), color=(0.28, 0.14, 0.08, 1.0)),
            _box_primitive(name="torso", center=(0, 0, 0.82), size=(0.42, 0.30, 0.64), color=blue),
            _box_primitive(name="left_arm", center=(0, -0.28, 0.82), size=(0.14, 0.18, 0.56), color=skin),
            _box_primitive(name="right_arm", center=(0, 0.28, 0.82), size=(0.14, 0.18, 0.56), color=skin),
            _box_primitive(name="left_leg", center=(-0.12, -0.08, 0.30), size=(0.16, 0.14, 0.56), color=(0.10, 0.30, 0.55, 1.0)),
            _box_primitive(name="right_leg", center=(0.12, 0.08, 0.30), size=(0.16, 0.14, 0.56), color=(0.10, 0.30, 0.55, 1.0)),
        ])
    elif "ground" in role or "environment" in role or "地" in desc:
        primitives.extend([
            _box_primitive(name="grass_tile", center=(0, 0, -0.06), size=(2.4, 2.4, 0.12), color=green),
            _box_primitive(name="dirt_path", center=(0, -0.55, 0.02), size=(2.2, 0.48, 0.05), color=(0.82, 0.56, 0.22, 1.0)),
        ])
    else:
        primitives.append(
            _box_primitive(name="generic_low_poly_prop", center=(0, 0, 0.35), size=(0.8, 0.8, 0.7), color=(0.80, 0.86, 0.92, 1.0))
        )

    return primitives


def _pack_f32(values: List[Tuple[float, float, float]]) -> bytes:
    """
    打包 float32 顶点数据。
    """
    flat: List[float] = []
    for x, y, z in values:
        flat.extend([x, y, z])
    return struct.pack("<" + "f" * len(flat), *flat)


def _pack_u16(values: List[int]) -> bytes:
    """
    打包 uint16 索引数据。
    """
    return struct.pack("<" + "H" * len(values), *values)


def _pad4(data: bytes, pad_byte: bytes = b"\x00") -> bytes:
    """
    GLB chunk 必须 4 字节对齐。
    """
    return data + pad_byte * ((4 - len(data) % 4) % 4)


def render_placeholder_glb(task: Dict[str, Any]) -> bytes:
    """
    生成一个角色化的低模 GLB 2.0 文件。

    这是本地程序化 mock，用来跑通 3D 资产文件、manifest、包体统计和后续
    GLB 替换流程；它比单三角形更像可识别的低模资产，但仍不是最终美术。
    """
    asset_id = str(task.get("asset_id") or "ASSET")
    primitives = _farm_primitives_for_task(task)
    bin_blob = b""
    buffer_views = []
    accessors = []
    materials = []
    mesh_primitives = []

    for idx, primitive in enumerate(primitives):
        positions = primitive["positions"]
        indices = primitive["indices"]
        color = primitive["color"]

        position_bytes = _pack_f32(positions)
        bin_blob = _pad4(bin_blob)
        position_offset = len(bin_blob)
        bin_blob += _pad4(position_bytes)
        buffer_views.append(
            {
                "buffer": 0,
                "byteOffset": position_offset,
                "byteLength": len(position_bytes),
                "target": 34962,
            }
        )
        position_view = len(buffer_views) - 1
        xs = [p[0] for p in positions]
        ys = [p[1] for p in positions]
        zs = [p[2] for p in positions]
        accessors.append(
            {
                "bufferView": position_view,
                "byteOffset": 0,
                "componentType": 5126,
                "count": len(positions),
                "type": "VEC3",
                "min": [min(xs), min(ys), min(zs)],
                "max": [max(xs), max(ys), max(zs)],
            }
        )
        position_accessor = len(accessors) - 1

        index_bytes = _pack_u16(indices)
        bin_blob = _pad4(bin_blob)
        index_offset = len(bin_blob)
        bin_blob += _pad4(index_bytes)
        buffer_views.append(
            {
                "buffer": 0,
                "byteOffset": index_offset,
                "byteLength": len(index_bytes),
                "target": 34963,
            }
        )
        index_view = len(buffer_views) - 1
        accessors.append(
            {
                "bufferView": index_view,
                "byteOffset": 0,
                "componentType": 5123,
                "count": len(indices),
                "type": "SCALAR",
                "min": [min(indices)],
                "max": [max(indices)],
            }
        )
        index_accessor = len(accessors) - 1

        materials.append(
            {
                "name": primitive["name"],
                "pbrMetallicRoughness": {
                    "baseColorFactor": list(color),
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.82,
                },
            }
        )
        mesh_primitives.append(
            {
                "attributes": {"POSITION": position_accessor},
                "indices": index_accessor,
                "material": idx,
                "mode": 4,
            }
        )

    json_chunk = {
        "asset": {
            "version": "2.0",
            "generator": "PlayMaker procedural low-poly placeholder generator",
            "copyright": "Local procedural mock asset, replace before production",
        },
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": asset_id}],
        "meshes": [
            {
                "name": f"{asset_id}_low_poly_mock",
                "primitives": mesh_primitives,
            }
        ],
        "materials": materials,
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
        "extras": {
            "playmaker_procedural_mock": True,
            "description": str(task.get("description") or ""),
            "asset_role": str(task.get("asset_role") or ""),
            "primitive_count": len(primitives),
        },
    }
    json_bytes = json.dumps(json_chunk, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    json_bytes = _pad4(json_bytes, b" ")
    bin_blob = _pad4(bin_blob)

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    header = b"glTF" + (2).to_bytes(4, "little") + total_len.to_bytes(4, "little")
    json_header = len(json_bytes).to_bytes(4, "little") + b"JSON"
    bin_header = len(bin_blob).to_bytes(4, "little") + b"BIN\x00"
    return header + json_header + json_bytes + bin_header + bin_blob


def render_placeholder_3d_preview_svg(task: Dict[str, Any]) -> str:
    """
    为程序化 GLB 生成一个可在工作台直接预览的 SVG 缩略图。

    这不是从 GLB 实时渲染，而是与 GLB 生成规则共享同一套角色判断，
    用来让策划在资产验收页快速识别“小鸡 / 机器 / 围栏 / 角色 / 地面”。
    """
    asset_id = html.escape(str(task.get("asset_id") or "ASSET"))
    role = str(task.get("asset_role") or "").lower()
    desc = str(task.get("description") or "").lower()
    description = html.escape(str(task.get("description") or "procedural low-poly mock"))
    palette = _palette_from_task(task)

    if "animal" in role or "chicken" in desc or "小鸡" in desc:
        title = "LOW POLY ANIMAL"
        figure = '''
  <ellipse cx="256" cy="286" rx="92" ry="54" fill="#FFE28A" filter="url(#shadow)"/>
  <circle cx="326" cy="240" r="38" fill="#FFE28A" filter="url(#shadow)"/>
  <path d="M308 196 L324 156 L340 196 Z" fill="#D93222"/>
  <path d="M354 240 L396 224 L354 260 Z" fill="#F28A21"/>
  <circle cx="335" cy="230" r="6" fill="#172033"/>
  <rect x="214" y="330" width="34" height="18" rx="9" fill="#F28A21"/>
  <rect x="274" y="330" width="34" height="18" rx="9" fill="#F28A21"/>
'''
    elif "machine" in role or "机器" in desc:
        title = "LOW POLY MACHINE"
        figure = '''
  <rect x="146" y="212" width="218" height="124" rx="26" fill="#EF4A36" filter="url(#shadow)"/>
  <rect x="194" y="244" width="112" height="48" rx="15" fill="#202B35" stroke="#DDE7D6" stroke-width="13"/>
  <rect x="288" y="176" width="92" height="104" rx="38" fill="#F05A42" filter="url(#shadow)"/>
  <rect x="348" y="286" width="108" height="32" rx="16" fill="#40536E"/>
  <rect x="150" y="336" width="236" height="24" rx="12" fill="#9D2D24"/>
'''
    elif "fence" in role or "栅栏" in desc:
        title = "LOW POLY FENCE"
        figure = '''
  <rect x="112" y="228" width="288" height="26" rx="13" fill="#C37B2D" filter="url(#shadow)"/>
  <rect x="112" y="302" width="288" height="24" rx="12" fill="#B46D28" filter="url(#shadow)"/>
  <rect x="132" y="176" width="32" height="190" rx="14" fill="#D58B39"/>
  <rect x="240" y="184" width="32" height="176" rx="14" fill="#C98132"/>
  <rect x="348" y="176" width="32" height="190" rx="14" fill="#D58B39"/>
'''
    elif "player" in role or "avatar" in role or "农场主" in desc:
        title = "LOW POLY AVATAR"
        figure = '''
  <circle cx="256" cy="174" r="42" fill="#E89B72" filter="url(#shadow)"/>
  <path d="M216 164 C224 110 294 112 304 164 C278 146 242 146 216 164 Z" fill="#65351F"/>
  <rect x="218" y="218" width="76" height="118" rx="28" fill="#2FAEEB" filter="url(#shadow)"/>
  <rect x="190" y="232" width="30" height="98" rx="15" fill="#E89B72"/>
  <rect x="292" y="232" width="30" height="98" rx="15" fill="#E89B72"/>
  <rect x="222" y="326" width="28" height="92" rx="14" fill="#265A8D"/>
  <rect x="262" y="326" width="28" height="92" rx="14" fill="#265A8D"/>
'''
    elif "ground" in role or "environment" in role or "地" in desc:
        title = "LOW POLY GROUND"
        figure = '''
  <path d="M256 146 L424 242 L256 338 L88 242 Z" fill="#68BE3A" filter="url(#shadow)"/>
  <path d="M112 244 L258 164 L400 244 L256 326 Z" fill="#7CCB45" opacity="0.82"/>
  <path d="M94 258 L232 338 L232 390 L94 310 Z" fill="#4F982A"/>
  <path d="M420 258 L280 338 L280 390 L420 310 Z" fill="#3F8424"/>
  <path d="M152 238 C216 222 282 268 360 246 L360 286 C292 308 210 264 152 284 Z" fill="#D19A44"/>
'''
    else:
        title = "LOW POLY PROP"
        figure = '''
  <path d="M256 150 L368 214 L256 278 L144 214 Z" fill="#DDE7EF" filter="url(#shadow)"/>
  <path d="M144 214 L256 278 L256 398 L144 334 Z" fill="#B8C7D3"/>
  <path d="M368 214 L256 278 L256 398 L368 334 Z" fill="#95A8B8"/>
'''

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{palette["secondary"]}"/>
      <stop offset="100%" stop-color="#FFFDF8"/>
    </linearGradient>
    <filter id="shadow" x="-20%" y="-20%" width="140%" height="150%">
      <feDropShadow dx="0" dy="16" stdDeviation="14" flood-color="#2E241A" flood-opacity="0.18"/>
    </filter>
    <style>
      .eyebrow {{ font-family: "Avenir Next", "PingFang SC", sans-serif; fill: {palette["primary"]}; font-size: 15px; font-weight: 850; letter-spacing: 2.5px; }}
      .label {{ font-family: Georgia, "Times New Roman", serif; fill: #24221F; font-size: 30px; font-weight: 800; }}
      .meta {{ font-family: "Avenir Next", "PingFang SC", sans-serif; fill: #746C61; font-size: 14px; font-weight: 650; }}
      .chip {{ font-family: "Avenir Next", "PingFang SC", sans-serif; fill: #ffffff; font-size: 13px; font-weight: 850; letter-spacing: 1px; }}
    </style>
  </defs>
  <rect width="512" height="512" rx="52" fill="url(#bg)"/>
  <circle cx="424" cy="78" r="104" fill="#FFFFFF" opacity="0.70"/>
  <circle cx="74" cy="418" r="124" fill="{palette["primary"]}" opacity="0.08"/>
  <text x="48" y="68" class="eyebrow">{html.escape(title)}</text>
  <text x="48" y="108" class="label">{asset_id}</text>
  <text x="48" y="136" class="meta">{description[:58]}</text>
  {figure}
  <rect x="326" y="448" width="134" height="34" rx="17" fill="{palette["accent"]}" opacity="0.88"/>
  <text x="346" y="471" class="chip">GLB PREVIEW</text>
</svg>
'''


def _load_json(path: Path) -> Dict[str, Any]:
    """
    读取 JSON 文件。
    """
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: Dict[str, Any]) -> None:
    """
    写 JSON 文件。
    """
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _update_manifest_entry(
    manifest: Dict[str, Any],
    asset_id: str,
    *,
    output_file: str,
    size_kb: float,
    status: str,
    generated_by: str,
    preview_file: Optional[str] = None,
) -> bool:
    """
    回写 manifest 中对应 asset 的状态。
    """
    for item in manifest.get("assets", []):
        if item.get("asset_id") == asset_id:
            item["status"] = status
            item["output_file"] = output_file
            item["actual_size_kb"] = size_kb
            item["generated_by"] = generated_by
            if preview_file:
                item["preview_file"] = preview_file
            return True
    return False


def _refresh_manifest_summary(manifest: Dict[str, Any]) -> None:
    """
    根据 assets 列表刷新 summary.status_counts 和 actual_total_kb。
    """
    status_counts: Dict[str, int] = {}
    actual_total_kb = 0.0
    copied_or_generated = 0
    for item in manifest.get("assets", []):
        status = item.get("status") or "unknown"
        status_counts[status] = status_counts.get(status, 0) + 1
        size = item.get("actual_size_kb")
        if isinstance(size, (int, float)):
            actual_total_kb += float(size)
        if status in ("resolved_reuse", "resolved_preset", "generated_placeholder_2d", "generated_placeholder_3d"):
            copied_or_generated += 1
    summary = manifest.setdefault("summary", {})
    summary["status_counts"] = status_counts
    summary["actual_total_kb"] = round(actual_total_kb, 2)
    summary["copied_or_generated_files"] = copied_or_generated


def generate_placeholder_assets(
    generation_tasks_path: str,
    *,
    manifest_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    执行最小 2D 占位生成。
    """
    tasks_path = Path(generation_tasks_path)
    if not tasks_path.exists():
        raise FileNotFoundError(f"❌ 找不到 generation_tasks.json：{tasks_path}")

    assets_dir = tasks_path.parent
    manifest_file = Path(manifest_path) if manifest_path else assets_dir / "manifest.json"
    if not manifest_file.exists():
        raise FileNotFoundError(f"❌ 找不到 assets manifest：{manifest_file}")

    tasks_data = _load_json(tasks_path)
    manifest = _load_json(manifest_file)

    results = []
    generated_2d_count = 0
    generated_3d_count = 0
    skipped_count = 0

    for task in tasks_data.get("tasks", []):
        task_id = task.get("task_id")
        asset_id = task.get("asset_id")
        kind = task.get("kind")
        if kind not in ("generate_2d", "generate_3d"):
            results.append(
                {
                    "task_id": task_id,
                    "asset_id": asset_id,
                    "kind": kind,
                    "status": "skipped_unsupported",
                    "output_file": None,
                }
            )
            skipped_count += 1
            continue

        if kind == "generate_2d":
            output_path = _svg_target_path(assets_dir, task.get("target_file"), str(asset_id or "asset"))
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(render_placeholder_svg(task), encoding="utf-8")
            status = "generated_placeholder_2d"
            generated_by = "placeholder_2d_generator"
            generated_2d_count += 1
        else:
            output_path = _glb_target_path(assets_dir, task.get("target_file"), str(asset_id or "asset"))
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(render_placeholder_glb(task))
            preview_path = _preview_target_path(assets_dir, str(asset_id or "asset"))
            preview_path.parent.mkdir(parents=True, exist_ok=True)
            preview_path.write_text(render_placeholder_3d_preview_svg(task), encoding="utf-8")
            status = "generated_placeholder_3d"
            generated_by = "placeholder_3d_generator"
            generated_3d_count += 1

        output_rel = str(output_path.relative_to(assets_dir))
        preview_rel = None
        if kind == "generate_3d":
            preview_rel = str(preview_path.relative_to(assets_dir))
        size_kb = round(output_path.stat().st_size / 1024, 2)
        updated = _update_manifest_entry(
            manifest,
            str(asset_id),
            output_file=output_rel,
            size_kb=size_kb,
            status=status,
            generated_by=generated_by,
            preview_file=preview_rel,
        )
        results.append(
            {
                "task_id": task_id,
                "asset_id": asset_id,
                "kind": kind,
                "status": status,
                "output_file": output_rel,
                "preview_file": preview_rel,
                "actual_size_kb": size_kb,
                "manifest_updated": updated,
            }
        )

    _refresh_manifest_summary(manifest)
    _write_json(manifest_file, manifest)

    results_data = {
        "version": "1.0",
        "summary": {
            "total_tasks": len(tasks_data.get("tasks", [])),
            "generated_placeholder_2d": generated_2d_count,
            "generated_placeholder_3d": generated_3d_count,
            "skipped": skipped_count,
        },
        "results": results,
    }
    results_path = assets_dir / "generation_results.json"
    _write_json(results_path, results_data)

    return {
        "assets_dir": assets_dir,
        "manifest_path": manifest_file,
        "results_path": results_path,
        "summary": results_data["summary"],
    }


if __name__ == "__main__":
    print("assets_generator 是内部模块，请通过 src.assets_generate 调用。")
