"""KardsLiker 工作区管理。

工作区是一段磁盘上的 mod 目录，包含 info.json、code/、data/ 等标准结构。
本模块负责选择/新建工作区、文件树、读写、结构校验与空文件生成。
"""
from __future__ import annotations

import ast
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from kl_s import analyze_s, load_standard

HERE = Path(__file__).resolve().parent
INDEX_FILE = HERE / "projects" / "last_workspace.json"

STANDARD_FILES: dict[str, str] = {
    "info.json": """{
  "name": "新 mod",
  "version": "0.1.0",
  "author": "",
  "description": "",
  "dependencies": []
}
""",
    "main.json": """{
  "version": 1,
  "sections": ["卡牌", "流程"],
  "fields": {
    "name": "卡牌名称",
    "id": "卡牌 ID（小写字母、数字、下划线）",
    "type": "类型：infantry/tank/artillery/fighter/bomber/order/countermeasure",
    "country": "国家：germany/britain/soviet/usa/japan 等",
    "rarity": "稀有度：standard/limited/special/elite/none",
    "cost": "花费 CT",
    "operation_cost": "行动花费 OC",
    "at": "攻击力 AT",
    "df": "防御力 DF",
    "keywords": "关键词列表，例如 [guard, blitz]",
    "related": "相关卡牌，显式声明，可为空列表",
    "art": "卡图文件名",
    "text": "卡面描述",
    "procedures": "流程名列表，例如 [a, b]"
  }
}
""",
    "kards.json": """{
  "version": 1,
  "terms": [
    { "name": "使用时", "group": "触发器", "label": "触发器：卡牌被使用时" },
    { "name": "部署", "group": "触发器", "label": "触发器：单位部署时" },
    { "name": "亡计", "group": "触发器", "label": "触发器：单位死亡时" },
    { "name": "使用的卡牌", "group": "筛选器", "label": "筛选器：使用的那张卡" },
    { "name": "部署的单位", "group": "筛选器", "label": "筛选器：本次部署的单位" },
    { "name": "亡计的单位", "group": "筛选器", "label": "筛选器：本次死亡的单位" },
    { "name": "draw", "group": "执行器", "label": "执行器：抽牌，例如 draw(敌方卡组)" },
    { "name": "伤害", "group": "执行器", "label": "执行器：造成伤害，例如 伤害(3, 敌方总部)" },
    { "name": "SELF", "group": "常量", "label": "常量：这张卡自身" }
  ]
}
""",
    "code/__init__.py": '"""mod 代码入口"""\n',
    "code/cards/__init__.py": '"""卡牌包"""\n',
    "code/keywords/__init__.py": '"""关键词包"""\n',
    "data/zh.json": "{}\n",
}
"""标准工作区应当存在的空文件及默认内容"""

STANDARD_ALIASES: dict[str, tuple[str, ...]] = {
    "main.json": ("main.kls", "main.s"),
    "kards.json": ("kards.kls", "kards.s"),
}
"""旧扩展名兼容：存在这些文件时不再要求新的 .json"""

TEXT_SUFFIXES = {
    ".py",
    ".json",
    ".md",
    ".txt",
    ".kl",
    ".kls",
    ".s",
    ".css",
    ".js",
    ".html",
    ".toml",
    ".yaml",
    ".yml",
    ".cfg",
    ".ini",
}


@dataclass
class Diagnostic:
    """一条校验结果。

    Attributes:
        path: 相对工作区根目录的路径, 空字符串表示工作区本身
        level: error / warning / info
        message: 说明
        line: 出错行号, 未知时为 0
    """

    path: str
    level: str
    message: str
    line: int = 0

    def to_dict(self) -> dict[str, Any]:
        """转换为可 JSON 序列化的字典。"""
        return {"path": self.path, "level": self.level, "message": self.message, "line": self.line}


def _empty_tree() -> list[dict[str, Any]]:
    """返回空文件树。"""
    return []


def _empty_diagnostics() -> list[dict[str, Any]]:
    """返回空诊断列表。"""
    return []


def _empty_strings() -> list[str]:
    """返回空字符串列表。"""
    return []


@dataclass
class WorkspaceInfo:
    """工作区状态。

    Attributes:
        root: 绝对路径
        name: 显示名
        kind: 识别出的工作区类型
        tree: 文件树
        diagnostics: 结构校验结果
        missing: 缺失的标准文件
    """

    root: str
    name: str
    kind: str
    tree: list[dict[str, Any]] = field(default_factory=_empty_tree)
    diagnostics: list[dict[str, Any]] = field(default_factory=_empty_diagnostics)
    missing: list[str] = field(default_factory=_empty_strings)

    def to_dict(self) -> dict[str, Any]:
        """转换为可 JSON 序列化的字典。"""
        return {
            "root": self.root,
            "name": self.name,
            "kind": self.kind,
            "tree": self.tree,
            "diagnostics": self.diagnostics,
            "missing": self.missing,
        }


def pick_folder(title: str = "选择工作区文件夹") -> str | None:
    """弹出系统文件夹选择框。

    Args:
        title: 对话框标题

    Returns:
        选中的绝对路径, 取消或不可用时返回 None
    """
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:  # noqa: BLE001 - 没有 tkinter 时退回手动输入
        return None
    try:
        window = tk.Tk()
        window.withdraw()
        # tkinter 的 attributes 重载在严格模式下会带出 Unknown, 运行行为本身没问题
        window.attributes("-topmost", True)  # pyright: ignore[reportUnknownMemberType]
        selected = filedialog.askdirectory(title=title)
        window.destroy()
    except Exception:  # noqa: BLE001 - 对话框异常时退回手动输入
        return None
    return str(Path(selected).resolve()) if selected else None


def load_last() -> str | None:
    """读取上次打开的工作区索引。

    Returns:
        上次的绝对路径, 不存在时返回 None
    """
    try:
        raw = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(raw, dict):
        return None
    data = cast(dict[str, object], raw)
    root = data.get("root")
    return root if isinstance(root, str) else None


def save_last(root: Path) -> None:
    """记录上次打开的工作区，只保存索引。

    Args:
        root: 工作区根目录
    """
    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    INDEX_FILE.write_text(
        json.dumps({"root": str(root.resolve())}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def relative(root: Path, path: Path) -> str:
    """返回相对工作区根目录的路径。

    Args:
        root: 工作区根目录
        path: 文件路径

    Returns:
        使用正斜杠的相对路径
    """
    return str(path.relative_to(root)).replace("\\", "/")


def safe_path(root: Path, relative_path: str) -> Path | None:
    """把相对路径限制在工作区内部。

    Args:
        root: 工作区根目录
        relative_path: 相对路径

    Returns:
        合法路径, 越界时返回 None
    """
    candidate = (root / relative_path).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def file_kind(path: Path) -> str:
    """根据路径和扩展名判断文件类别。

    Args:
        path: 文件路径

    Returns:
        info / card / keyword / json / python / kl / asset / text / other
    """
    suffix = path.suffix.lower()
    parts = {part.lower() for part in path.parts}
    if path.name == "info.json":
        return "info"
    if suffix == ".py":
        if path.name == "__init__.py":
            return "python"
        if "cards" in parts:
            return "card"
        if "keywords" in parts:
            return "keyword"
        return "python"
    if suffix == ".json":
        return "json"
    if suffix == ".kl":
        return "kl"
    if suffix in {".kls", ".s"}:
        return "standard"
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"}:
        return "asset"
    if suffix in TEXT_SUFFIXES:
        return "text"
    return "other"


def build_tree(root: Path) -> list[dict[str, Any]]:
    """构建工作区文件树。

    Args:
        root: 工作区根目录

    Returns:
        文件和目录节点列表
    """
    def walk(directory: Path) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        try:
            children = sorted(directory.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        except OSError:
            return items
        for child in children:
            if child.name in {"__pycache__", ".git", ".idea", ".vscode"}:
                continue
            if child.name.startswith(".") and child.name not in {".gitignore"}:
                continue
            if child.is_dir():
                items.append(
                    {
                        "name": child.name,
                        "path": relative(root, child),
                        "type": "dir",
                        "children": walk(child),
                    }
                )
            else:
                items.append(
                    {
                        "name": child.name,
                        "path": relative(root, child),
                        "type": "file",
                        "kind": file_kind(child),
                        "size": child.stat().st_size if child.exists() else 0,
                    }
                )
        return items

    return walk(root)


def detect_kind(root: Path) -> str:
    """判断工作区类型。

    Args:
        root: 工作区根目录

    Returns:
        mod / empty / unknown
    """
    if (root / "info.json").is_file() or (root / "code").is_dir():
        return "mod"
    try:
        if not any(root.iterdir()):
            return "empty"
    except OSError:
        return "unknown"
    return "unknown"


def missing_standard(root: Path) -> list[str]:
    """返回缺失的标准文件。

    Args:
        root: 工作区根目录

    Returns:
        缺失文件的相对路径列表
    """
    return [
        name
        for name in STANDARD_FILES
        if not (root / name).is_file()
        and not any((root / alias).is_file() for alias in STANDARD_ALIASES.get(name, ()))
    ]


def scaffold(root: Path) -> list[str]:
    """补齐缺失的标准空文件。

    Args:
        root: 工作区根目录

    Returns:
        新建的文件相对路径列表
    """
    created: list[str] = []
    for name, content in STANDARD_FILES.items():
        target = root / name
        if target.is_file() or any(
            (root / alias).is_file() for alias in STANDARD_ALIASES.get(name, ())
        ):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        created.append(name)
    return created


def _python_diagnostics(path: Path, rel: str, content: str) -> list[Diagnostic]:
    """检查 Python 文件。

    Args:
        path: 文件路径
        rel: 相对路径
        content: 文件内容

    Returns:
        诊断列表
    """
    result: list[Diagnostic] = []
    try:
        tree = ast.parse(content, filename=rel)
    except SyntaxError as exc:
        return [
            Diagnostic(
                rel,
                "error",
                f"Python 语法错误：{exc.msg}",
                int(exc.lineno or 0),
            )
        ]
    kind = file_kind(path)
    if kind == "card":
        assigned = any(
            isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "CARD_DATA" for target in node.targets)
            for node in tree.body
        )
        if not assigned:
            result.append(Diagnostic(rel, "warning", "未找到 CARD_DATA，加载器会跳过此卡牌"))
        else:
            result.append(Diagnostic(rel, "info", "卡牌文件结构正常"))
    elif kind == "keyword":
        assigned = any(
            isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "KEYWORD" for target in node.targets)
            for node in tree.body
        )
        if not assigned:
            result.append(Diagnostic(rel, "warning", "未找到 KEYWORD，加载器会跳过此关键词"))
    return result


def _json_diagnostics(rel: str, content: str) -> list[Diagnostic]:
    """检查 JSON 文件。

    Args:
        rel: 相对路径
        content: 文件内容

    Returns:
        诊断列表
    """
    try:
        data = json.loads(content)
    except ValueError as exc:
        line = getattr(exc, "lineno", 0)
        return [Diagnostic(rel, "error", f"JSON 解析失败：{exc}", int(line or 0))]
    if rel.endswith("info.json"):
        result: list[Diagnostic] = []
        if not isinstance(data, dict):
            return [Diagnostic(rel, "error", "info.json 必须是对象")]
        info = cast(dict[str, object], data)
        required = ("name", "version", "author", "description", "dependencies")
        for key in required:
            if key not in info:
                result.append(Diagnostic(rel, "warning", f"缺少字段 {key}"))
        deps = info.get("dependencies")
        if not isinstance(deps, list) or any(
            not isinstance(item, str) for item in cast(list[object], deps)
        ):
            result.append(Diagnostic(rel, "error", "dependencies 必须是字符串数组"))
        return result or [Diagnostic(rel, "info", "info.json 正常")]
    return []


def _kl_diagnostics(rel: str, content: str, root: Path | None = None) -> list[Diagnostic]:
    """检查 KL / S 文件。

    Args:
        rel: 相对路径
        content: 文件内容
        root: 工作区根目录，用于读取 main.kls / kards.kls

    Returns:
        诊断列表
    """
    mode = "standard" if rel.lower().endswith((".kls", ".s")) else "card"
    standard = load_standard(root)
    result = analyze_s(content, mode=mode, standard=standard)
    raw = result.get("diagnostics")
    items: list[dict[str, object]] = (
        cast(list[dict[str, object]], raw) if isinstance(raw, list) else []
    )
    diagnostics: list[Diagnostic] = []
    for item in items:
        level = item.get("level")
        message = item.get("message")
        line = item.get("line")
        diagnostics.append(
            Diagnostic(
                rel,
                level if isinstance(level, str) else "info",
                message if isinstance(message, str) else str(message),
                line if isinstance(line, int) else 0,
            )
        )
    if not diagnostics:
        diagnostics.append(Diagnostic(rel, "info", "KL 语法正常"))
    return diagnostics


def validate_content(root: Path, rel: str, content: str) -> list[dict[str, Any]]:
    """校验单个文件内容。

    Args:
        root: 工作区根目录
        rel: 相对路径
        content: 文件内容

    Returns:
        诊断字典列表
    """
    path = root / rel
    suffix = path.suffix.lower()
    diagnostics: list[Diagnostic]
    if suffix == ".py":
        diagnostics = _python_diagnostics(path, rel, content)
    elif suffix == ".json":
        diagnostics = _json_diagnostics(rel, content)
    elif suffix in {".kl", ".kls", ".s"}:
        diagnostics = _kl_diagnostics(rel, content, root)
    else:
        diagnostics = []
    return [item.to_dict() for item in diagnostics]


def validate_workspace(root: Path) -> list[dict[str, Any]]:
    """校验整个工作区结构。

    Args:
        root: 工作区根目录

    Returns:
        诊断字典列表
    """
    result: list[Diagnostic] = []
    kind = detect_kind(root)
    if kind == "empty":
        result.append(Diagnostic("", "warning", "工作区为空，可一键生成标准空文件"))
        return [item.to_dict() for item in result]
    if kind == "unknown":
        result.append(
            Diagnostic("", "warning", "未识别出 mod 结构，仍可编辑文件；可用“生成标准文件”补齐 info.json/code/data")
        )
    for name in missing_standard(root):
        result.append(Diagnostic("", "warning", f"缺少标准文件：{name}"))
    info = root / "info.json"
    if info.is_file():
        try:
            result.extend(_json_diagnostics("info.json", info.read_text(encoding="utf-8")))
        except OSError as exc:
            result.append(Diagnostic("info.json", "error", f"读取失败：{exc}"))
    cards_dir = root / "code" / "cards"
    if cards_dir.is_dir():
        for path in cards_dir.rglob("*.py"):
            if path.name == "__init__.py":
                continue
            rel = relative(root, path)
            try:
                result.extend(_python_diagnostics(path, rel, path.read_text(encoding="utf-8")))
            except OSError:
                continue
    keywords_dir = root / "code" / "keywords"
    if keywords_dir.is_dir():
        for path in keywords_dir.glob("*.py"):
            if path.name == "__init__.py":
                continue
            rel = relative(root, path)
            try:
                result.extend(_python_diagnostics(path, rel, path.read_text(encoding="utf-8")))
            except OSError:
                continue
    data_dir = root / "data"
    if data_dir.is_dir():
        for path in data_dir.rglob("*.json"):
            rel = relative(root, path)
            try:
                result.extend(_json_diagnostics(rel, path.read_text(encoding="utf-8")))
            except OSError:
                continue
    for pattern in ("*.kls", "*.s", "*.kl"):
        for path in sorted(root.glob(pattern)):
            rel = relative(root, path)
            try:
                result.extend(_kl_diagnostics(rel, path.read_text(encoding="utf-8"), root))
            except OSError:
                continue
    return [item.to_dict() for item in result]
