"""KardsLiker 本地服务与 API 骨架。

启动后会提供一个浏览器 IDE：

- 项目文件浏览
- Python 文件编辑与运行
- KL 语言检查
- 原版 KARDS DIY 卡面制作器
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

from kl_s import analyze_s, load_standard
import workspace

_FROZEN = bool(getattr(sys, "frozen", False))
HERE = Path(str(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)))
PROJECT_ROOT = HERE if _FROZEN else HERE.parent
GAME_ROOT = PROJECT_ROOT / "kardslike"
WEB_ROOT = HERE / "web"
FORGE_ROOT = HERE / "forge" / "kards_diy_web"
EDIT_ROOTS = (GAME_ROOT / "mods", GAME_ROOT)
KEYWORD_DIR = GAME_ROOT / "mods" / "kards" / "code" / "keywords"
MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
}


def safe_file(relative: str) -> Path | None:
    """把项目相对路径限制在允许编辑的目录内。"""
    path = (PROJECT_ROOT / relative).resolve()
    for root in EDIT_ROOTS:
        try:
            path.relative_to(root.resolve())
            return path if path.is_file() else None
        except ValueError:
            continue
    return None



PROJECTS_DIR = HERE / "projects"
CURRENT_WORKSPACE: Path | None = None
_CARD_INDEX_CACHE: list[dict[str, object]] | None = None
_CARD_INDEX_KEY = ""
_CARD_INDEX_LOCK = threading.Lock()
CARD_TYPE_MAP = {
    "infantry": "INFANTRY",
    "tank": "TANK",
    "artillery": "ARTILLERY",
    "fighter": "FIGHTER",
    "bomber": "BOMBER",
    "order": "ORDER",
    "countermeasure": "COUNTERMEASURE",
}
COUNTRY_MAP = {
    "germany": ("GERMANY", "Germany"),
    "britain": ("BRITAIN", "Britain"),
    "japan": ("JAPAN", "Japan"),
    "soviet": ("SOVIET", "Soviet"),
    "usa": ("USA", "USA"),
    "france": ("FRANCE", "France"),
    "italy": ("ITALY", "Italy"),
    "poland": ("POLAND", "Poland"),
    "finland": ("FINLAND", "Finland"),
    "anzac": ("ANZAC", "Anzac"),
    "neutral": ("NEUTRAL", "Neutral"),
}
RARITY_MAP = {
    "standard": "STANDARD",
    "limited": "LIMITED",
    "special": "SPECIAL",
    "elite": "ELITE",
    "none": "NONE",
}
KL_TYPE_NAMES = {
    "infantry": "步兵",
    "tank": "坦克",
    "artillery": "炮兵",
    "fighter": "战斗机",
    "bomber": "轰炸机",
    "order": "指令",
    "countermeasure": "反制",
}
KL_COUNTRY_NAMES = {
    "germany": "德国",
    "britain": "英国",
    "japan": "日本",
    "soviet": "苏联",
    "usa": "美国",
    "france": "法国",
    "italy": "意大利",
    "poland": "波兰",
    "finland": "芬兰",
    "anzac": "澳新",
    "neutral": "中立",
}
KL_RARITY_NAMES = {
    "standard": "标准",
    "limited": "限定",
    "special": "特殊",
    "elite": "精英",
    "none": "衍生",
}


def _safe_id(value: object) -> str:
    raw = str(value or "new_card").strip().lower().replace(" ", "_")
    return "".join(char for char in raw if char.isalnum() or char in "_-") or "new_card"


def _safe_asset_name(value: object) -> str:
    """清理上传卡图的文件名，保留扩展名。

    Args:
        value: 原始文件名

    Returns:
        只含字母、数字、下划线、短横线和点的安全文件名
    """
    raw = str(value or "upload.png").strip().replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = "".join(char for char in raw if char.isalnum() or char in "_-.")
    if not cleaned:
        cleaned = "upload.png"
    if "." not in cleaned:
        cleaned += ".png"
    return cleaned


def _as_int(value: object, default: int = 0) -> int:
    """把表单里的数字安全地转成整数。

    Args:
        value: 字段值
        default: 无法转换时的默认值

    Returns:
        整数
    """
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value.strip() or default)
        except ValueError:
            return default
    return default


def _string_list(value: object) -> list[str]:
    """把逗号字符串或列表统一成去空的字符串列表。

    Args:
        value: 表单字段

    Returns:
        字符串列表
    """
    if isinstance(value, str):
        items = value.split(",")
    elif isinstance(value, list):
        items = [str(item) for item in value]
    else:
        return []
    return [item.strip() for item in items if item and item.strip()]


def _kl_value(value: object) -> str:
    """把 Python 值写成 KL 字面量。

    Args:
        value: 字段值

    Returns:
        KL 源码片段
    """
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return "[" + ", ".join(_kl_value(item) for item in value) + "]"
    if isinstance(value, int):
        return str(value)
    return json.dumps(str(value), ensure_ascii=False)


def generate_kl(data: dict[str, object]) -> str:
    """由卡牌表单生成 S 方言 KL 源码。

    Args:
        data: 卡牌表单数据

    Returns:
        KL 源码
    """
    keyword_list = _string_list(data.get("keywords") or "")
    related = _string_list(data.get("related") or "")
    fields: list[tuple[str, object]] = [
        ("名称", str(data.get("name", "未命名卡牌"))),
        ("编号", _safe_id(data.get("id"))),
        (
            "类型",
            KL_TYPE_NAMES.get(
                str(data.get("type", "infantry")), str(data.get("type", "infantry"))
            ),
        ),
        (
            "国家",
            KL_COUNTRY_NAMES.get(
                str(data.get("country", "soviet")), str(data.get("country", "soviet"))
            ),
        ),
        (
            "稀有度",
            KL_RARITY_NAMES.get(
                str(data.get("rarity", "standard")), str(data.get("rarity", "standard"))
            ),
        ),
        ("花费", _as_int(data.get("cost"))),
        ("行动花费", _as_int(data.get("operation_cost"))),
        ("攻击", _as_int(data.get("at"))),
        ("防御", _as_int(data.get("df"))),
        ("关键词", keyword_list),
        ("相关卡牌", related),
        ("卡图", str(data.get("art", "") or "")),
        ("描述", str(data.get("text", ""))),
    ]
    lines = ["导入", "    main.common", "    kards", "", "卡牌"]
    for key, value in fields:
        if key == "关键词" and not value:
            continue
        lines.append(f"    {key}: {_kl_value(value)}")
    return "\n".join(lines)


def generate_python(data: dict[str, object]) -> str:
    """由卡牌表单生成可直接放入 mods 的卡牌 Python 骨架。"""
    country_name, folder = COUNTRY_MAP.get(str(data.get("country", "soviet")), ("SOVIET", "Soviet"))
    type_name = CARD_TYPE_MAP.get(str(data.get("type", "infantry")), "INFANTRY")
    rarity_name = RARITY_MAP.get(str(data.get("rarity", "standard")), "STANDARD")
    name = str(data.get("name", "未命名卡牌"))
    text = str(data.get("text", ""))
    art = str(data.get("art", "") or "")
    art_line = f'    art="{art}",\n' if art else ""
    procedures = str(data.get("procedures", "") or "").strip()
    keyword_ids = [item.lower() for item in _string_list(data.get("keywords") or "")]
    keyword_names: list[str] = []
    keyword_imports = ""
    for keyword_id in keyword_ids:
        identifier = "".join(char if char.isalnum() or char == "_" else "_" for char in keyword_id)
        if not identifier or not identifier[0].isalpha():
            continue
        alias = identifier.upper()
        keyword_imports += f"from mods.kards.code.keywords.{identifier} import KEYWORD as {alias}\n"
        keyword_names.append(alias)
    keywords_line = f"    keywords=[{', '.join(keyword_names)}],\n" if keyword_names else ""
    related = _string_list(data.get("related") or "")
    related_line = f"    related={json.dumps(related, ensure_ascii=False)},\n"
    procedure_block = ""
    if procedures:
        procedure_block = "\n\n# KL SET_PROCEDURES\n" + "\n".join(
            "# " + line for line in procedures.splitlines()
        )
    return f"""# {name}
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import CardData, CardType, Country, Rarity
{keyword_imports}
CARD_DATA = CardData(
    type=CardType.{type_name},
    country=Country.{country_name},
    cost={_as_int(data.get("cost"))},
    display_name={json.dumps(name, ensure_ascii=False)},
    text={json.dumps(text, ensure_ascii=False)},
{art_line}{keywords_line}{related_line}    rare=Rarity.{rarity_name},
    at={_as_int(data.get("at"))},
    df={_as_int(data.get("df"))},
    operation_cost={_as_int(data.get("operation_cost"))},
)
{procedure_block}
"""


def card_paths(data: dict[str, object]) -> tuple[Path, Path]:
    """返回卡牌项目 JSON 与 Python 输出路径。"""
    card_id = _safe_id(data.get("id"))
    file_id = card_id[5:] if card_id.startswith("card_") else card_id
    _, folder = COUNTRY_MAP.get(str(data.get("country", "soviet")), ("SOVIET", "Soviet"))
    project = PROJECTS_DIR / f"{card_id}.json"
    python = GAME_ROOT / "mods" / "kards" / "code" / "cards" / folder / f"card_{file_id}.py"
    return project, python


def load_projects() -> list[dict[str, object]]:
    """读取已保存的卡牌项目。"""
    result: list[dict[str, object]] = []
    if PROJECTS_DIR.is_dir():
        for path in sorted(PROJECTS_DIR.glob("*.json")):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(raw, dict):
                result.append(raw)
    return result



def load_keywords() -> list[dict[str, str]]:
    """从 mod 关键词文件读取可导入的关键词。"""
    result: list[dict[str, str]] = []
    if not KEYWORD_DIR.is_dir():
        return result
    for path in sorted(KEYWORD_DIR.glob("*.py")):
        if path.stem.startswith("_"):
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except OSError:
            continue
        match = re.search(r'name\s*=\s*["\']([^"\']+)["\']', source)
        result.append(
            {
                "id": path.stem,
                "name": match.group(1) if match else path.stem,
                "path": f"kardslike/mods/kards/code/keywords/{path.name}",
            }
        )
    return result


def _extract_field(pattern: str, text: str) -> str:
    """从卡牌源码里提取一个字符串字段。

    Args:
        pattern: 正则表达式，第一个分组为字段值
        text: 源码

    Returns:
        字段值，找不到时为空字符串
    """
    match = re.search(pattern, text)
    return match.group(1) if match else ""


def _find_art(mod_root: Path, country: str, art_name: str) -> Path | None:
    """在 mod 的 assets/cards 下查找卡图。

    Args:
        mod_root: mod 根目录
        country: 国家枚举名
        art_name: art 字段里的文件名

    Returns:
        找到的图片路径
    """
    _, folder = COUNTRY_MAP.get(country.lower(), ("", "Neutral"))
    cards_root = mod_root / "assets" / "cards"
    if art_name:
        candidate = cards_root / folder / art_name
        if candidate.is_file():
            return candidate
        if cards_root.is_dir():
            for path in cards_root.rglob(art_name):
                if path.is_file():
                    return path
    return None


CARD_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".bmp"}


def build_card_index(workspace_root: Path | None) -> list[dict[str, object]]:
    """扫描工作区与所有 mod，生成卡名/卡图索引。

    Args:
        workspace_root: 当前打开的工作区，可以为 None

    Returns:
        卡牌元数据列表
    """
    roots: list[Path] = []
    if workspace_root is not None and workspace_root.is_dir():
        roots.append(workspace_root)
    mods_root = GAME_ROOT / "mods"
    if mods_root.is_dir():
        roots.extend(path for path in sorted(mods_root.iterdir()) if path.is_dir())

    cards: dict[tuple[str, str], dict[str, object]] = {}
    seen_roots: set[Path] = set()
    mods_root_resolved = mods_root.resolve()
    workspace_resolved = workspace_root.resolve() if workspace_root is not None else None
    for mod_root in roots:
        try:
            resolved = mod_root.resolve()
        except OSError:
            continue
        if resolved in seen_roots:
            continue
        seen_roots.add(resolved)
        if resolved.is_relative_to(mods_root_resolved):
            prefix = f"/api/asset?path={quote(resolved.relative_to(PROJECT_ROOT).as_posix())}"
            separator = "/"
        elif workspace_resolved is not None and resolved == workspace_resolved:
            prefix = "/api/ws/asset?path="
            separator = ""
        else:
            prefix = ""
            separator = ""

        def asset_url(path: Path, prefix: str = prefix, separator: str = separator, mod_root: Path = mod_root) -> str:
            if not prefix:
                return ""
            try:
                relative = path.relative_to(mod_root).as_posix()
            except ValueError:
                return ""
            return f"{prefix}{separator}{quote(relative)}"

        cards_dir = mod_root / "code" / "cards"
        if cards_dir.is_dir():
            for path in cards_dir.rglob("*.py"):
                if path.name == "__init__.py":
                    continue
                try:
                    source = path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    continue
                display_name = _extract_field(
                    r"display_name\s*=\s*[\"']((?:\\.|[^\"'])*)[\"']", source
                )
                art_name = _extract_field(r"art\s*=\s*[\"']([^\"']+)[\"']", source)
                country = _extract_field(r"country\s*=\s*Country\.(\w+)", source)
                name = display_name or path.stem.removeprefix("card_")
                art_path = _find_art(mod_root, country, art_name)
                if art_path is None and art_name:
                    art_path = _find_art(mod_root, country, Path(art_name).name)
                art_url = asset_url(art_path) if art_path is not None else ""
                cards.setdefault(
                    (name, art_name or path.stem),
                    {
                        "name": name,
                        "art_stem": Path(art_name).stem if art_name else path.stem,
                        "art_url": art_url,
                        "mod": mod_root.name,
                        "source": "card",
                    },
                )
        assets_root = mod_root / "assets" / "cards"
        if assets_root.is_dir():
            for path in assets_root.rglob("*"):
                if not path.is_file() or path.suffix.lower() not in CARD_IMAGE_SUFFIXES:
                    continue
                name = path.stem
                cards.setdefault(
                    (name, name),
                    {
                        "name": name,
                        "art_stem": path.stem,
                        "art_url": asset_url(path),
                        "mod": mod_root.name,
                        "source": "asset",
                    },
                )
    return sorted(cards.values(), key=lambda item: str(item.get("name", "")))


def get_card_index(workspace_root: Path | None) -> list[dict[str, object]]:
    """返回带缓存的卡牌索引。

    Args:
        workspace_root: 当前工作区

    Returns:
        卡牌元数据列表
    """
    global _CARD_INDEX_CACHE, _CARD_INDEX_KEY
    key = str(workspace_root.resolve()) if workspace_root is not None else ""
    with _CARD_INDEX_LOCK:
        if _CARD_INDEX_CACHE is not None and _CARD_INDEX_KEY == key:
            return _CARD_INDEX_CACHE
        cards = build_card_index(workspace_root)
        _CARD_INDEX_CACHE = cards
        _CARD_INDEX_KEY = key
        return cards


def invalidate_card_index() -> None:
    """清空卡牌索引缓存。"""
    global _CARD_INDEX_CACHE, _CARD_INDEX_KEY
    with _CARD_INDEX_LOCK:
        _CARD_INDEX_CACHE = None
        _CARD_INDEX_KEY = ""


def _save_data_url(data_url: str, target: Path) -> None:
    """把 base64 data URL 写入文件。

    Args:
        data_url: data:image/png;base64,...
        target: 目标文件
    """
    header, encoded = data_url.split(",", 1)
    if "base64" not in header:
        raise ValueError("只支持 base64 data URL")
    target.write_bytes(base64.b64decode(encoded))


def _ask_save_path(default_name: str) -> str | None:
    """弹出保存文件对话框。

    Args:
        default_name: 默认文件名

    Returns:
        选中的绝对路径，取消时返回 None
    """
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:  # noqa: BLE001 - 没有 tkinter 时由调用方处理
        return None
    try:
        window = tk.Tk()
        window.withdraw()
        window.attributes("-topmost", True)  # pyright: ignore[reportUnknownMemberType]
        path = filedialog.asksaveasfilename(
            title="导出卡图",
            defaultextension=".png",
            initialfile=default_name,
            filetypes=[("PNG 图片", "*.png")],
        )
        window.destroy()
    except Exception:  # noqa: BLE001 - 对话框异常时返回取消
        return None
    return str(Path(path).resolve()) if path else None



def generate_workspace_python(data: dict[str, object]) -> str:
    """生成适合独立工作区的卡牌 Python 文件。

    以向上查找 main.py 的方式定位游戏根目录, 不依赖固定层级。

    Args:
        data: 卡牌表单数据

    Returns:
        Python 源码
    """
    country_name, _ = COUNTRY_MAP.get(str(data.get("country", "soviet")), ("SOVIET", "Soviet"))
    type_name = CARD_TYPE_MAP.get(str(data.get("type", "infantry")), "INFANTRY")
    rarity_name = RARITY_MAP.get(str(data.get("rarity", "standard")), "STANDARD")
    name = str(data.get("name", "未命名卡牌"))
    text = str(data.get("text", ""))
    art = str(data.get("art", "") or "")
    art_line = f'    art="{art}",\n' if art else ""
    raw_keywords = data.get("keywords") or []
    if isinstance(raw_keywords, str):
        raw_keywords = [part.strip() for part in raw_keywords.split(",")]
    keyword_ids = [
        str(item).strip().lower()
        for item in raw_keywords
        if str(item).strip()
    ] if isinstance(raw_keywords, list) else []
    keyword_names: list[str] = []
    keyword_imports = ""
    for keyword_id in keyword_ids:
        identifier = "".join(char if char.isalnum() or char == "_" else "_" for char in keyword_id)
        if not identifier or not identifier[0].isalpha():
            continue
        alias = identifier.upper()
        keyword_imports += f"from mods.kards.code.keywords.{identifier} import KEYWORD as {alias}\n"
        keyword_names.append(alias)
    keywords_line = f"    keywords=[{', '.join(keyword_names)}],\n" if keyword_names else ""
    related = _string_list(data.get("related") or "")
    related_line = f"    related={json.dumps(related, ensure_ascii=False)},\n"
    procedures = str(data.get("procedures", "") or "").strip()
    procedure_block = ""
    if procedures:
        procedure_block = "\n# KL PROCEDURES\n" + "\n".join(
            "# " + line for line in procedures.splitlines()
        ) + "\n"
    return f"""# {name}
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve()
for _parent in _ROOT.parents:
    if (_parent / "main.py").is_file():
        if str(_parent) not in sys.path:
            sys.path.insert(0, str(_parent))
        break

from main import CardData, CardType, Country, Rarity
{keyword_imports}
CARD_DATA = CardData(
    type=CardType.{type_name},
    country=Country.{country_name},
    cost={_as_int(data.get("cost"))},
    display_name={json.dumps(name, ensure_ascii=False)},
    text={json.dumps(text, ensure_ascii=False)},
{art_line}{keywords_line}{related_line}    rare=Rarity.{rarity_name},
    at={_as_int(data.get("at"))},
    df={_as_int(data.get("df"))},
    operation_cost={_as_int(data.get("operation_cost"))},
)
{procedure_block}"""


class KardsLikerHandler(BaseHTTPRequestHandler):
    """KardsLiker HTTP 处理器。"""

    server_version = "KardsLiker/0.1"

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))

    def send_json(self, data: object, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> object:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8"))

    def serve_file(self, path: Path) -> None:
        if not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")
            return
        data = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", MIME.get(path.suffix.lower(), "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def workspace_payload(self) -> dict[str, object] | None:
        """返回当前工作区快照。"""
        root = CURRENT_WORKSPACE
        if root is None or not root.is_dir():
            return None
        info = workspace.WorkspaceInfo(
            root=str(root),
            name=root.name,
            kind=workspace.detect_kind(root),
            tree=workspace.build_tree(root),
            diagnostics=workspace.validate_workspace(root),
            missing=workspace.missing_standard(root),
        )
        return info.to_dict()

    def open_workspace(self, path: str) -> dict[str, object]:
        """打开并记录一个工作区。"""
        global CURRENT_WORKSPACE
        root = Path(path).expanduser().resolve()
        if not root.is_dir():
            return {"ok": False, "error": f"目录不存在: {root}"}
        CURRENT_WORKSPACE = root
        workspace.save_last(root)
        invalidate_card_index()
        threading.Thread(target=get_card_index, args=(root,), daemon=True).start()
        return {"ok": True, "workspace": self.workspace_payload()}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/ws":
            last = workspace.load_last()
            available = bool(last) and Path(last).is_dir()
            self.send_json(
                {
                    "ok": True,
                    "workspace": self.workspace_payload(),
                    "last": last if available else None,
                }
            )
            return
        if parsed.path == "/api/ws/tree":
            root = CURRENT_WORKSPACE
            if root is None or not root.is_dir():
                self.send_json({"ok": False, "error": "没有打开的工作区"}, 400)
                return
            self.send_json({"ok": True, "tree": workspace.build_tree(root)})
            return
        if parsed.path == "/api/ws/file":
            root = CURRENT_WORKSPACE
            relative = parse_qs(parsed.query).get("path", [""])[0]
            path = workspace.safe_path(root, relative) if root is not None else None
            if root is None or path is None or not path.is_file():
                self.send_json({"ok": False, "error": "文件不存在或不在工作区"}, 404)
                return
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                self.send_json({"ok": False, "error": f"读取失败: {exc}"}, 400)
                return
            self.send_json(
                {
                    "ok": True,
                    "path": relative,
                    "content": content,
                    "diagnostics": workspace.validate_content(root, relative, content),
                }
            )
            return
        if parsed.path == "/api/ws/asset":
            root = CURRENT_WORKSPACE
            relative = parse_qs(parsed.query).get("path", [""])[0]
            path = workspace.safe_path(root, relative) if root is not None else None
            if path is None or not path.is_file():
                self.send_json({"ok": False, "error": "资源不存在"}, 404)
                return
            if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".bmp"}:
                self.send_json({"ok": False, "error": "不是图片资源"}, 400)
                return
            self.serve_file(path)
            return
        if parsed.path == "/api/ws/cards":
            self.send_json({"ok": True, "cards": get_card_index(CURRENT_WORKSPACE)})
            return
        if parsed.path == "/api/asset":
            relative = parse_qs(parsed.query).get("path", [""])[0]
            path = (PROJECT_ROOT / relative).resolve()
            mods_root = (GAME_ROOT / "mods").resolve()
            if not path.is_relative_to(mods_root) or not path.is_file():
                self.send_json({"ok": False, "error": "资源不存在"}, 404)
                return
            if path.suffix.lower() not in CARD_IMAGE_SUFFIXES:
                self.send_json({"ok": False, "error": "不是图片资源"}, 400)
                return
            self.serve_file(path)
            return
        if parsed.path == "/api/keywords":
            self.send_json({"ok": True, "keywords": load_keywords()})
            return
        if parsed.path == "/api/files":
            files: list[str] = []
            for root in EDIT_ROOTS:
                if not root.is_dir():
                    continue
                for path in sorted(root.rglob("*")):
                    if path.is_file() and path.suffix in {".py", ".json", ".md", ".txt", ".kl", ".kls", ".s"}:
                        files.append(str(path.relative_to(PROJECT_ROOT)).replace("\\", "/"))
            self.send_json({"ok": True, "files": files[:1000]})
            return
        if parsed.path == "/api/cards":
            self.send_json({"ok": True, "cards": load_projects()})
            return
        if parsed.path == "/api/file":
            relative = parse_qs(parsed.query).get("path", [""])[0]
            path = safe_file(relative)
            if path is None:
                self.send_json({"ok": False, "error": "文件不在可编辑目录内"}, 404)
                return
            self.send_json({"ok": True, "path": relative, "content": path.read_text(encoding="utf-8")})
            return
        if parsed.path.startswith("/forge/"):
            relative = unquote(parsed.path[len("/forge/") :]) or "index.html"
            candidate = (FORGE_ROOT / relative).resolve()
            if FORGE_ROOT.resolve() not in candidate.parents and candidate != FORGE_ROOT.resolve():
                self.send_error(HTTPStatus.NOT_FOUND, "Not found")
                return
            self.serve_file(candidate)
            return
        relative = parsed.path.lstrip("/") or "index.html"
        candidate = (WEB_ROOT / relative).resolve()
        if WEB_ROOT in candidate.parents or candidate == WEB_ROOT:
            self.serve_file(candidate)
        else:
            self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:
        global CURRENT_WORKSPACE
        parsed = urlparse(self.path)
        try:
            payload = self.read_json()
        except (ValueError, UnicodeDecodeError) as exc:
            self.send_json({"ok": False, "error": f"JSON 无效: {exc}"}, 400)
            return
        if parsed.path == "/api/ws/open":
            if not isinstance(payload, dict):
                payload = {}
            chosen = payload.get("path")
            if not isinstance(chosen, str) or not chosen.strip():
                chosen = workspace.pick_folder()
            if not chosen:
                self.send_json({"ok": False, "error": "已取消选择"}, 400)
                return
            self.send_json(self.open_workspace(chosen))
            return
        if parsed.path == "/api/ws/new":
            if not isinstance(payload, dict):
                payload = {}
            parent = payload.get("parent")
            if not isinstance(parent, str) or not parent.strip():
                parent = workspace.pick_folder("选择新工作区的存放位置")
            if not parent:
                self.send_json({"ok": False, "error": "已取消选择"}, 400)
                return
            name = _safe_id(payload.get("name") or "my_mod")
            root = Path(parent).expanduser().resolve() / name
            try:
                root.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                self.send_json({"ok": False, "error": f"创建失败: {exc}"}, 400)
                return
            created = workspace.scaffold(root)
            CURRENT_WORKSPACE = root
            workspace.save_last(root)
            invalidate_card_index()
            threading.Thread(target=get_card_index, args=(root,), daemon=True).start()
            self.send_json(
                {
                    "ok": True,
                    "created": created,
                    "workspace": self.workspace_payload(),
                }
            )
            return
        if parsed.path == "/api/ws/last":
            last = workspace.load_last()
            if not last or not Path(last).is_dir():
                self.send_json({"ok": False, "error": "没有可用的上次工作区记录"}, 404)
                return
            self.send_json(self.open_workspace(last))
            return
        if parsed.path == "/api/ws/scaffold":
            root = CURRENT_WORKSPACE
            if root is None:
                self.send_json({"ok": False, "error": "没有打开的工作区"}, 400)
                return
            created = workspace.scaffold(root)
            self.send_json({"ok": True, "created": created, "workspace": self.workspace_payload()})
            return
        if parsed.path == "/api/ws/asset":
            root = CURRENT_WORKSPACE
            if root is None:
                self.send_json({"ok": False, "error": "没有打开的工作区"}, 400)
                return
            if not isinstance(payload, dict):
                self.send_json({"ok": False, "error": "请求体必须是对象"}, 400)
                return
            raw = payload.get("data")
            if not isinstance(raw, str) or "," not in raw:
                self.send_json({"ok": False, "error": "需要 data URL"}, 400)
                return
            header, encoded = raw.split(",", 1)
            if "base64" not in header:
                self.send_json({"ok": False, "error": "只支持 base64 data URL"}, 400)
                return
            try:
                binary = base64.b64decode(encoded)
            except ValueError:
                self.send_json({"ok": False, "error": "图片数据损坏"}, 400)
                return
            country = _safe_id(payload.get("country") or "neutral")
            name = _safe_asset_name(payload.get("name"))
            relative = f"assets/cards/{country}/{name}"
            path = workspace.safe_path(root, relative)
            if path is None:
                self.send_json({"ok": False, "error": "路径不合法"}, 400)
                return
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(binary)
            except OSError as exc:
                self.send_json({"ok": False, "error": f"写入失败: {exc}"}, 400)
                return
            invalidate_card_index()
            self.send_json({"ok": True, "path": relative})
            return
        if parsed.path == "/api/forge/export":
            if not isinstance(payload, dict):
                self.send_json({"ok": False, "error": "请求体必须是对象"}, 400)
                return
            raw = payload.get("data")
            if not isinstance(raw, str) or "," not in raw:
                self.send_json({"ok": False, "error": "需要图片 data URL"}, 400)
                return
            default_name = _safe_asset_name(payload.get("name") or "卡图.png")
            if not default_name.lower().endswith(".png"):
                default_name += ".png"
            target_text = _ask_save_path(default_name)
            if not target_text:
                self.send_json({"ok": False, "error": "已取消保存"}, 400)
                return
            target = Path(target_text)
            try:
                _save_data_url(raw, target)
            except (ValueError, OSError) as exc:
                self.send_json({"ok": False, "error": f"保存失败: {exc}"}, 400)
                return
            self.send_json({"ok": True, "path": str(target)})
            return
        if parsed.path == "/api/ws/validate":
            root = CURRENT_WORKSPACE
            if root is None:
                self.send_json({"ok": False, "error": "没有打开的工作区"}, 400)
                return
            if not isinstance(payload, dict):
                payload = {}
            rel = payload.get("path")
            content = payload.get("content")
            if isinstance(rel, str) and isinstance(content, str):
                self.send_json(
                    {"ok": True, "diagnostics": workspace.validate_content(root, rel, content)}
                )
            else:
                self.send_json({"ok": True, "diagnostics": workspace.validate_workspace(root)})
            return
        if parsed.path == "/api/ws/file":
            root = CURRENT_WORKSPACE
            if root is None:
                self.send_json({"ok": False, "error": "没有打开的工作区"}, 400)
                return
            if not isinstance(payload, dict):
                self.send_json({"ok": False, "error": "请求体必须是对象"}, 400)
                return
            rel = payload.get("path")
            content = payload.get("content")
            if not isinstance(rel, str) or not isinstance(content, str):
                self.send_json({"ok": False, "error": "需要 path 和 content"}, 400)
                return
            path = workspace.safe_path(root, rel)
            if path is None:
                self.send_json({"ok": False, "error": "文件不在工作区内"}, 403)
                return
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            except OSError as exc:
                self.send_json({"ok": False, "error": f"写入失败: {exc}"}, 400)
                return
            invalidate_card_index()
            self.send_json(
                {
                    "ok": True,
                    "path": rel,
                    "diagnostics": workspace.validate_content(root, rel, content),
                    "workspace": self.workspace_payload(),
                }
            )
            return
        if parsed.path == "/api/kl/compile":
            if not isinstance(payload, dict):
                self.send_json({"ok": False, "error": "请求体必须是对象"}, 400)
                return
            source = payload.get("source")
            if not isinstance(source, str):
                self.send_json({"ok": False, "error": "需要 source"}, 400)
                return
            standard = load_standard(CURRENT_WORKSPACE)
            result = analyze_s(source, mode="card", standard=standard)
            errors = [item for item in result["diagnostics"] if item["level"] == "error"]
            if errors:
                self.send_json(
                    {
                        "ok": False,
                        "error": f"KL 语法错误：{errors[0]['message']}",
                        "diagnostics": result["diagnostics"],
                    },
                    400,
                )
                return
            items: list[dict[str, object]] = []
            for declaration in result["cards"]:
                fields = declaration.get("fields") if isinstance(declaration, dict) else None
                if not isinstance(fields, dict):
                    continue
                data = dict(fields)
                data["procedures"] = str(declaration.get("procedures", "") or "")
                card_id = _safe_id(data.get("id") or data.get("name"))
                data["id"] = card_id
                file_id = card_id[5:] if card_id.startswith("card_") else card_id
                _, folder = COUNTRY_MAP.get(str(data.get("country", "soviet")), ("SOVIET", "Soviet"))
                items.append(
                    {
                        "name": str(data.get("name", "")),
                        "path": f"code/cards/{folder}/card_{file_id}.py",
                        "python": generate_workspace_python(data),
                    }
                )
            self.send_json({"ok": True, "items": items})
            return
        if parsed.path == "/api/ws/card":
            if not isinstance(payload, dict):
                self.send_json({"ok": False, "error": "请求体必须是对象"}, 400)
                return
            card_id = _safe_id(payload.get("id"))
            file_id = card_id[5:] if card_id.startswith("card_") else card_id
            _, folder = COUNTRY_MAP.get(str(payload.get("country", "soviet")), ("SOVIET", "Soviet"))
            suggested = f"code/cards/{folder}/card_{file_id}.py"
            self.send_json(
                {
                    "ok": True,
                    "id": card_id,
                    "kl": generate_kl(payload),
                    "python": generate_workspace_python(payload),
                    "path": suggested,
                }
            )
            return
        if parsed.path == "/api/file":
            if not isinstance(payload, dict):
                self.send_json({"ok": False, "error": "请求体必须是对象"}, 400)
                return
            relative = payload.get("path")
            content = payload.get("content")
            if not isinstance(relative, str) or not isinstance(content, str):
                self.send_json({"ok": False, "error": "需要 path 和 content"}, 400)
                return
            path = safe_file(relative)
            if path is None:
                # 允许保存尚未存在的新文件
                candidate = (PROJECT_ROOT / relative).resolve()
                if any(str(candidate).startswith(str(root.resolve())) for root in EDIT_ROOTS):
                    candidate.parent.mkdir(parents=True, exist_ok=True)
                    path = candidate
            if path is None:
                self.send_json({"ok": False, "error": "文件不在可编辑目录内"}, 403)
                return
            path.write_text(content, encoding="utf-8")
            self.send_json({"ok": True, "path": str(path.relative_to(PROJECT_ROOT)).replace("\\", "/")})
            return
        if parsed.path == "/api/run":
            if not isinstance(payload, dict) or not isinstance(payload.get("path"), str):
                self.send_json({"ok": False, "error": "需要 path"}, 400)
                return
            path = safe_file(payload["path"])
            if path is None or path.suffix != ".py":
                self.send_json({"ok": False, "error": "只能运行可编辑目录内的 .py 文件"}, 403)
                return
            try:
                result = subprocess.run(
                    [sys.executable, str(path)],
                    cwd=str(PROJECT_ROOT),
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.send_json(
                    {
                        "ok": True,
                        "returncode": result.returncode,
                        "stdout": result.stdout[-20000:],
                        "stderr": result.stderr[-20000:],
                    }
                )
            except subprocess.TimeoutExpired:
                self.send_json({"ok": False, "error": "运行超时（30 秒）"}, 408)
            except OSError as exc:
                self.send_json({"ok": False, "error": str(exc)}, 500)
            return
        if parsed.path == "/api/card/generate":
            if not isinstance(payload, dict):
                self.send_json({"ok": False, "error": "请求体必须是对象"}, 400)
                return
            _, py_path = card_paths(payload)
            self.send_json(
                {
                    "ok": True,
                    "id": _safe_id(payload.get("id")),
                    "kl": generate_kl(payload),
                    "python": generate_python(payload),
                    "target": str(py_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                }
            )
            return
        if parsed.path == "/api/card/save":
            if not isinstance(payload, dict):
                self.send_json({"ok": False, "error": "请求体必须是对象"}, 400)
                return
            project, py_path = card_paths(payload)
            PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
            project.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            written = False
            if bool(payload.get("write_py")):
                py_path.parent.mkdir(parents=True, exist_ok=True)
                py_path.write_text(generate_python(payload), encoding="utf-8")
                written = True
            self.send_json(
                {
                    "ok": True,
                    "project": str(project.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                    "python": str(py_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                    "written": written,
                }
            )
            return
        if parsed.path == "/api/kl":
            if not isinstance(payload, dict) or not isinstance(payload.get("source"), str):
                self.send_json({"ok": False, "error": "需要 source"}, 400)
                return
            mode = "standard" if payload.get("mode") == "standard" else "card"
            standard = load_standard(CURRENT_WORKSPACE)
            result = analyze_s(payload["source"], mode=mode, standard=standard)
            self.send_json(
                {
                    "ok": True,
                    "ast": result["cards"],
                    "diagnostics": result["diagnostics"],
                    "standard": standard,
                    "sections": result["sections"],
                    "imports": result["imports"],
                    "fields": result["fields"],
                    "procedures": {
                        str(item.get("name", "")): item
                        for item in result.get("procedure_views", [])
                    },
                }
            )
            return
        self.send_json({"ok": False, "error": "未知 API"}, 404)


def main() -> None:
    parser = argparse.ArgumentParser(description="KardsLiker 本地 IDE")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not WEB_ROOT.is_dir():
        raise SystemExit(f"缺少 web 目录: {WEB_ROOT}")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), KardsLikerHandler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"KardsLiker: {url}")
    print(f"Card Forge: {url}forge/")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
