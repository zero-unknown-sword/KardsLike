"""KL 的 S 方言解析器。

S 方言以声明段组织，缩进决定层级：

    # 注释
    IMPORT
        main.common
        kards

    CARD
        name: "虎式坦克"
        cost: 4
        related: ["虎式", "虎王"]
        procedures: [a]

    PROCEDURES
        def a
            trigger: 部署
            filter: 部署的单位
            action: draw(敌方卡组)

支持的内容：

- 段：STANDARD / IMPORT / CARD / PROCEDURES
- 卡牌字段：JSON 风格的字符串、数字、布尔、列表
- 流程：``def 名字`` + 缩进字段，支持 ``for n:`` 循环块
- 表达式：``== + - * /``、函数调用、``lambda:``、``SELF``

``main.json`` 是每个 mod 的语法支持库，``kards.json`` 提供运行时内置操作；
旧版 ``main.kls`` / ``main.s`` 仍然兼容。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SECTION_ALIASES = {
    "STANDARD": "STANDARD",
    "标准": "STANDARD",
    "IMPORT": "IMPORT",
    "导入": "IMPORT",
    "CARD": "CARD",
    "卡牌": "CARD",
    "PROCEDURES": "PROCEDURES",
    "流程": "PROCEDURES",
}
"""段名的中英文写法，统一映射到内部英文名。"""

SECTION_NAMES = set(SECTION_ALIASES)
SECTION_ORDER = {"STANDARD": 0, "IMPORT": 1, "CARD": 2, "PROCEDURES": 3}

DEFAULT_FIELD_LABELS: dict[str, str] = {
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
    "procedures": "流程名列表，例如 [a, b]",
}

DEFAULT_TERMS: list[dict[str, str]] = [
    {"name": "使用时", "label": "触发器：卡牌被使用时", "group": "触发器"},
    {"name": "部署", "label": "触发器：单位部署时", "group": "触发器"},
    {"name": "亡计", "label": "触发器：单位死亡时", "group": "触发器"},
    {"name": "使用的卡牌", "label": "筛选器：使用的那张卡", "group": "筛选器"},
    {"name": "部署的单位", "label": "筛选器：本次部署的单位", "group": "筛选器"},
    {"name": "亡计的单位", "label": "筛选器：本次死亡的单位", "group": "筛选器"},
    {"name": "draw", "label": "执行器：抽牌，例如 draw(敌方卡组)", "group": "执行器"},
    {"name": "伤害", "label": "执行器：造成伤害，例如 伤害(3, 敌方总部)", "group": "执行器"},
    {"name": "SELF", "label": "常量：这张卡自身", "group": "常量"},
]

FIELD_ALIASES: dict[str, str] = {
    "name": "name",
    "id": "id",
    "type": "type",
    "country": "country",
    "faction": "country",
    "rarity": "rarity",
    "rare": "rarity",
    "cost": "cost",
    "ct": "cost",
    "operation_cost": "operation_cost",
    "operationcost": "operation_cost",
    "oc": "operation_cost",
    "op": "operation_cost",
    "at": "at",
    "attack": "at",
    "df": "df",
    "defense": "df",
    "defence": "df",
    "keywords": "keywords",
    "related": "related",
    "art": "art",
    "text": "text",
    "description": "text",
    "desc": "text",
    "body": "text",
    "procedures": "procedures",
    "名称": "name",
    "名字": "name",
    "编号": "id",
    "标识": "id",
    "类型": "type",
    "国家": "country",
    "阵营": "country",
    "稀有度": "rarity",
    "稀有": "rarity",
    "花费": "cost",
    "费用": "cost",
    "成本": "cost",
    "行动花费": "operation_cost",
    "行动费用": "operation_cost",
    "攻击": "at",
    "攻击力": "at",
    "防御": "df",
    "防御力": "df",
    "关键词": "keywords",
    "相关卡牌": "related",
    "相关": "related",
    "卡图": "art",
    "卡面": "art",
    "描述": "text",
    "文本": "text",
    "效果": "text",
    "流程": "procedures",
    "流程列表": "procedures",
}

TEXT_FIELDS = {"name", "id", "text", "art"}
INTEGER_FIELDS = {"cost": (0, 99), "operation_cost": (0, 9), "at": (0, 99), "df": (0, 99)}
LIST_FIELDS = {"keywords", "related", "procedures"}
REQUIRED_FIELDS = ("name",)
RECOMMENDED_FIELDS = ("type", "country", "cost", "related")
PROCEDURE_KEY_ALIASES = {
    "触发": "trigger",
    "触发器": "trigger",
    "筛选": "filter",
    "筛选器": "filter",
    "动作": "action",
    "执行": "action",
    "执行器": "action",
    "条件": "condition",
    "目标": "target",
    "备注": "note",
}
PROCEDURE_KEYS = {
    "trigger",
    "filter",
    "action",
    "condition",
    "target",
    "note",
    "伤害",
    "抽牌",
}
KNOWN_TRIGGERS = {"使用时", "部署", "亡计"}
KNOWN_FILTERS = {"使用的卡牌", "部署的单位", "亡计的单位"}

TYPE_ALIASES = {
    "inf": "infantry",
    "infantry": "infantry",
    "tank": "tank",
    "tk": "tank",
    "art": "artillery",
    "artillery": "artillery",
    "ftr": "fighter",
    "fighter": "fighter",
    "bmb": "bomber",
    "bomber": "bomber",
    "ord": "order",
    "order": "order",
    "ctr": "countermeasure",
    "countermeasure": "countermeasure",
    "步兵": "infantry",
    "坦克": "tank",
    "炮兵": "artillery",
    "火炮": "artillery",
    "战斗机": "fighter",
    "轰炸机": "bomber",
    "指令": "order",
    "反制": "countermeasure",
}
COUNTRY_ALIASES = {
    "germany": "germany",
    "ger": "germany",
    "ge": "germany",
    "de": "germany",
    "德国": "germany",
    "britain": "britain",
    "bri": "britain",
    "uk": "britain",
    "br": "britain",
    "英国": "britain",
    "soviet": "soviet",
    "sov": "soviet",
    "ussr": "soviet",
    "su": "soviet",
    "苏联": "soviet",
    "usa": "usa",
    "us": "usa",
    "ame": "usa",
    "美国": "usa",
    "japan": "japan",
    "jpn": "japan",
    "jp": "japan",
    "日本": "japan",
    "france": "france",
    "fra": "france",
    "fr": "france",
    "法国": "france",
    "italy": "italy",
    "ita": "italy",
    "it": "italy",
    "意大利": "italy",
    "poland": "poland",
    "pol": "poland",
    "pl": "poland",
    "波兰": "poland",
    "finland": "finland",
    "fin": "finland",
    "fi": "finland",
    "芬兰": "finland",
    "anzac": "anzac",
    "anz": "anzac",
    "an": "anzac",
    "澳新": "anzac",
    "neutral": "neutral",
    "neu": "neutral",
    "ne": "neutral",
    "中立": "neutral",
}
RARITY_ALIASES = {
    "standard": "standard",
    "普通": "standard",
    "标准": "standard",
    "limited": "limited",
    "限定": "limited",
    "special": "special",
    "特殊": "special",
    "elite": "elite",
    "精英": "elite",
    "none": "none",
    "衍生": "none",
}
ALLOWED_TYPES = {"infantry", "tank", "artillery", "fighter", "bomber", "order", "countermeasure"}
ALLOWED_COUNTRIES = {
    "germany", "britain", "japan", "soviet", "usa", "france",
    "italy", "poland", "finland", "anzac", "neutral",
}
ALLOWED_RARITIES = {"standard", "limited", "special", "elite", "none"}


class KLError(ValueError):
    """KL 语法错误。

    Attributes:
        message: 错误说明
        line: 出错行号, 未知时为 0
        column: 出错列号, 未知时为 0
    """

    def __init__(self, message: str, line: int = 0, column: int = 0) -> None:
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column


@dataclass
class Diagnostic:
    """一条 KL 诊断。

    Attributes:
        level: error / warning / info
        message: 说明
        line: 行号, 未知时为 0
        column: 列号, 未知时为 0
    """

    level: str
    message: str
    line: int = 0
    column: int = 0

    def to_dict(self) -> dict[str, Any]:
        """转换为可 JSON 序列化的字典。"""
        return {
            "level": self.level,
            "message": self.message,
            "line": self.line,
            "column": self.column,
        }


@dataclass
class Token:
    """S 表达式 token。

    Attributes:
        kind: IDENT / STRING / NUMBER / OP / PUNCT / EOF
        value: 原始值
        column: 1 起始列号
    """

    kind: str
    value: str
    column: int


def _strip_comment(text: str) -> str:
    """移除字符串之外的行注释。

    Args:
        text: 单行源码

    Returns:
        去掉 ``#`` 注释后的内容
    """
    quote = False
    escaped = False
    for index, char in enumerate(text):
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quote = False
            continue
        if char == '"':
            quote = True
        elif char == "#":
            return text[:index]
    return text


def _indent(raw: str) -> int:
    """返回一行的缩进宽度，Tab 按 4 个空格计算。"""
    width = 0
    for char in raw:
        if char == " ":
            width += 1
        elif char == "\t":
            width += 4
        else:
            break
    return width


def lex_line(text: str, line: int) -> list[Token]:
    """把一行 S 表达式切成 token。

    Args:
        text: 单行源码（已去掉注释）
        line: 行号，用于报错

    Returns:
        token 列表，末尾带 EOF

    Raises:
        KLError: 存在无法识别的字符或未闭合的字符串
    """
    tokens: list[Token] = []
    index = 0
    length = len(text)
    while index < length:
        char = text[index]
        column = index + 1
        if char in " \t":
            index += 1
            continue
        if char == '"':
            cursor = index + 1
            parts: list[str] = []
            while cursor < length and text[cursor] != '"':
                if text[cursor] == "\\" and cursor + 1 < length:
                    escaped = text[cursor + 1]
                    parts.append({"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}.get(escaped, escaped))
                    cursor += 2
                    continue
                parts.append(text[cursor])
                cursor += 1
            if cursor >= length:
                raise KLError("字符串未闭合", line, column)
            tokens.append(Token("STRING", "".join(parts), column))
            index = cursor + 1
            continue
        if char.isdigit():
            cursor = index + 1
            while cursor < length and text[cursor].isdigit():
                cursor += 1
            tokens.append(Token("NUMBER", text[index:cursor], column))
            index = cursor
            continue
        if char.isalpha() or char == "_":
            cursor = index + 1
            while cursor < length and (text[cursor].isalnum() or text[cursor] == "_"):
                cursor += 1
            tokens.append(Token("IDENT", text[index:cursor], column))
            index = cursor
            continue
        two = text[index : index + 2]
        if two in {"==", "!=", ">=", "<="}:
            tokens.append(Token("OP", two, column))
            index += 2
            continue
        if char in "+-*/<>":
            tokens.append(Token("OP", char, column))
            index += 1
            continue
        if char in ":,[]()":
            tokens.append(Token("PUNCT", char, column))
            index += 1
            continue
        raise KLError(f"无法识别的字符 {char!r}", line, column)
    tokens.append(Token("EOF", "", length + 1))
    return tokens


class _ExpressionParser:
    """S 表达式递归下降解析器。

    优先级从低到高：比较 -> 加减 -> 乘除 -> 一元 -> 原子。
    """

    def __init__(self, tokens: list[Token], line: int) -> None:
        self.tokens = tokens
        self.line = line
        self.index = 0

    def current(self) -> Token:
        return self.tokens[self.index]

    def advance(self) -> Token:
        token = self.current()
        self.index += 1
        return token

    def accept(self, kind: str, value: str | None = None) -> Token | None:
        token = self.current()
        if token.kind != kind:
            return None
        if value is not None and token.value != value:
            return None
        self.index += 1
        return token

    def expect(self, kind: str, value: str | None = None) -> Token:
        token = self.accept(kind, value)
        if token is None:
            current = self.current()
            wanted = value or kind
            raise KLError(
                f"需要 {wanted!r}，实际为 {current.value or '行尾'!r}",
                self.line,
                current.column,
            )
        return token

    def parse(self) -> Any:
        value = self.comparison()
        if self.current().kind != "EOF":
            token = self.current()
            raise KLError(f"多余的内容 {token.value!r}", self.line, token.column)
        return value

    def comparison(self) -> Any:
        value = self.additive()
        while True:
            token = self.accept("OP", "==") or self.accept("OP", "!=")
            if token is None:
                return value
            right = self.additive()
            value = {"op": token.value, "left": value, "right": right}

    def additive(self) -> Any:
        value = self.multiplicative()
        while True:
            token = self.current()
            if token.kind != "OP" or token.value not in {"+", "-"}:
                return value
            self.advance()
            right = self.multiplicative()
            value = {"op": token.value, "left": value, "right": right}

    def multiplicative(self) -> Any:
        value = self.unary()
        while True:
            token = self.current()
            if token.kind != "OP" or token.value not in {"*", "/"}:
                return value
            self.advance()
            right = self.unary()
            value = {"op": token.value, "left": value, "right": right}

    def unary(self) -> Any:
        token = self.current()
        if token.kind == "OP" and token.value in {"-", "+"}:
            self.advance()
            value = self.unary()
            if token.value == "-" and isinstance(value, int):
                return -value
            return {"op": token.value, "left": 0, "right": value}
        return self.primary()

    def primary(self) -> Any:
        token = self.current()
        if token.kind == "NUMBER":
            self.advance()
            return int(token.value)
        if token.kind == "STRING":
            self.advance()
            return token.value
        if token.kind == "PUNCT" and token.value == "[":
            self.advance()
            items: list[Any] = []
            if self.current().kind == "PUNCT" and self.current().value == "]":
                self.advance()
                return items
            while True:
                items.append(self.comparison())
                if self.accept("PUNCT", ",") is not None:
                    continue
                self.expect("PUNCT", "]")
                return items
        if token.kind == "PUNCT" and token.value == "(":
            self.advance()
            value = self.comparison()
            self.expect("PUNCT", ")")
            return value
        if token.kind == "IDENT":
            self.advance()
            lowered = token.value.lower()
            if lowered in {"true", "false"}:
                return lowered == "true"
            if lowered == "lambda":
                parameter = ""
                if self.current().kind == "IDENT":
                    parameter = self.advance().value
                self.expect("PUNCT", ":")
                return {"lambda": self.comparison(), "parameter": parameter}
            if self.accept("PUNCT", "(") is not None:
                arguments: list[Any] = []
                if self.current().kind == "PUNCT" and self.current().value == ")":
                    self.advance()
                    return {"call": token.value, "args": arguments}
                while True:
                    arguments.append(self.comparison())
                    if self.accept("PUNCT", ",") is not None:
                        continue
                    self.expect("PUNCT", ")")
                    return {"call": token.value, "args": arguments}
            return token.value
        raise KLError(
            f"无法解析的值 {token.value or '行尾'!r}",
            self.line,
            token.column,
        )


def parse_expression(text: str, line: int) -> Any:
    """解析一段 S 表达式。

    Args:
        text: 表达式文本
        line: 行号

    Returns:
        字符串 / 整数 / 布尔 / 列表 / 运算与调用字典

    Raises:
        KLError: 表达式不合法
    """
    return _ExpressionParser(lex_line(text, line), line).parse()


def _call_name(value: Any) -> str:
    """从表达式结果中取出函数名，非调用返回空字符串。"""
    if isinstance(value, dict) and "call" in value:
        return str(value["call"])
    return ""


def _normalize_type(value: Any) -> str:
    text = str(value).strip().lower()
    return TYPE_ALIASES.get(text, text)


def _normalize_country(value: Any) -> str:
    text = str(value).strip().strip('"').lower()
    text = text.rsplit("/", 1)[-1]
    return COUNTRY_ALIASES.get(text, text)


def _normalize_rarity(value: Any) -> str:
    text = str(value).strip().strip('"').lower()
    return RARITY_ALIASES.get(text, text)


def _split_field(text: str, line: int) -> tuple[str, str]:
    """把 ``key: value`` 拆成键和值。

    Args:
        text: 去掉缩进的行
        line: 行号

    Returns:
        (键, 值文本)

    Raises:
        KLError: 缺少冒号或键为空
    """
    if ":" not in text:
        raise KLError("字段需要写成 键: 值", line)
    key, value = text.split(":", 1)
    key = key.strip()
    if not key:
        raise KLError("字段名为空", line)
    return key, value.strip()


def _section_on_line(text: str) -> str | None:
    """判断整行是否为段声明，返回内部段名。"""
    match = re.fullmatch(r"([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*)\s*:?", text)
    if not match:
        return None
    name = match.group(1)
    return SECTION_ALIASES.get(name.upper(), SECTION_ALIASES.get(name))


def _parse_procedure_body(
    lines: list[str],
    start: int,
    parent_indent: int,
    diagnostics: list[Diagnostic],
) -> tuple[list[dict[str, Any]], int]:
    """解析流程体，支持 ``for n:`` 嵌套。

    Args:
        lines: 全部源码行
        start: 起始行下标
        parent_indent: 父级缩进，遇到不深于此的行结束
        diagnostics: 诊断收集器

    Returns:
        (语句列表, 结束行下标)
    """
    statements: list[dict[str, Any]] = []
    index = start
    while index < len(lines):
        raw = lines[index]
        stripped = _strip_comment(raw).strip()
        if not stripped:
            index += 1
            continue
        indent = _indent(raw)
        if indent <= parent_indent:
            break
        line_no = index + 1
        for_match = re.fullmatch(r"for\s+(\d+)\s*:", stripped)
        if for_match is not None:
            count = int(for_match.group(1))
            if count <= 0:
                diagnostics.append(Diagnostic("error", "for 的次数必须大于 0", line_no))
            statement: dict[str, Any] = {
                "kind": "for",
                "count": count,
                "line": line_no,
                "body": [],
            }
            body, index = _parse_procedure_body(lines, index + 1, indent, diagnostics)
            statement["body"] = body
            statements.append(statement)
            continue
        if stripped.startswith(("def ", "定义 ")):
            diagnostics.append(Diagnostic("error", "流程里不能再定义流程", line_no))
            index += 1
            continue
        try:
            key, value_text = _split_field(stripped, line_no)
        except KLError as exc:
            diagnostics.append(Diagnostic("error", exc.message, exc.line))
            index += 1
            continue
        canonical_key = PROCEDURE_KEY_ALIASES.get(key, key.lower())
        if canonical_key not in PROCEDURE_KEYS and key not in PROCEDURE_KEYS:
            diagnostics.append(Diagnostic("warning", f"未知流程字段 {key}", line_no))
        if not value_text:
            diagnostics.append(Diagnostic("error", f"{key} 缺少值", line_no))
            index += 1
            continue
        try:
            value = parse_expression(value_text, line_no)
        except KLError as exc:
            diagnostics.append(Diagnostic("error", exc.message, exc.line))
            index += 1
            continue
        statements.append(
            {
                "kind": "field",
                "key": canonical_key,
                "value": value,
                "line": line_no,
                "raw": stripped,
            }
        )
        index += 1
    return statements, index


def analyze_s(
    source: str,
    mode: str = "card",
    standard: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """解析 S 方言并返回诊断。

    Args:
        source: 源码
        mode: ``card`` 表示卡牌文件，``standard`` 表示 .kls 语法库
        standard: 由 main.kls 得到的字段与内置操作说明

    Returns:
        包含 cards / diagnostics / sections / imports / fields / procedures / standard 的字典
    """
    lines = source.splitlines()
    diagnostics: list[Diagnostic] = []
    sections: list[dict[str, Any]] = []
    imports: list[str] = []
    dependencies: list[str] = []
    fields: dict[str, Any] = {}
    field_lines: dict[str, int] = {}
    proc_defs: dict[str, dict[str, Any]] = {}
    standard_entries: list[dict[str, Any]] = []
    card_labels: dict[str, str] = {}
    current: str | None = None
    last_order = -1
    seen: set[str] = set()
    index = 0

    while index < len(lines):
        raw = lines[index]
        line_no = index + 1
        stripped = _strip_comment(raw).strip()
        if not stripped:
            index += 1
            continue
        indent = _indent(raw)
        section = _section_on_line(stripped) if indent == 0 else None
        if section is not None:
            current = section
            sections.append({"name": section, "line": line_no})
            order = SECTION_ORDER[section]
            if order < last_order:
                diagnostics.append(
                    Diagnostic(
                        "error",
                        "段顺序错误：应按 STANDARD -> IMPORT -> CARD -> PROCEDURES 排列",
                        line_no,
                    )
                )
            last_order = max(last_order, order)
            if section in seen:
                diagnostics.append(Diagnostic("warning", f"{section} 段重复", line_no))
            seen.add(section)
            index += 1
            continue
        if current is None:
            diagnostics.append(
                Diagnostic(
                    "error",
                    "顶格内容只能是 STANDARD / IMPORT / CARD / PROCEDURES 段",
                    line_no,
                )
            )
            index += 1
            continue
        if current == "STANDARD":
            label = ""
            name = stripped
            if ":" in stripped:
                name, label_text = _split_field(stripped, line_no)
                try:
                    label_value = parse_expression(label_text, line_no)
                except KLError as exc:
                    diagnostics.append(Diagnostic("error", exc.message, exc.line))
                    label_value = ""
                label = str(label_value)
            if not re.fullmatch(r"[A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*", name):
                diagnostics.append(Diagnostic("error", f"STANDARD 名称不合法: {name!r}", line_no))
            standard_entries.append({"name": name, "label": label, "line": line_no})
            index += 1
            continue
        if current == "IMPORT":
            value = stripped.rstrip(",").strip()
            if not re.fullmatch(r"[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)*", value):
                diagnostics.append(Diagnostic("error", f"IMPORT 路径不合法: {value!r}", line_no))
            elif value not in imports:
                imports.append(value)
            index += 1
            continue
        if current == "CARD":
            try:
                key, value_text = _split_field(stripped, line_no)
            except KLError as exc:
                diagnostics.append(Diagnostic("error", exc.message, exc.line))
                index += 1
                continue
            normalized = FIELD_ALIASES.get(key.lower(), "")
            if not normalized:
                diagnostics.append(Diagnostic("warning", f"未知卡牌字段 {key}", line_no))
            if not value_text:
                diagnostics.append(Diagnostic("error", f"{key} 缺少值", line_no))
                index += 1
                continue
            if normalized in TEXT_FIELDS and not value_text.startswith('"'):
                diagnostics.append(Diagnostic("warning", f"{key} 建议使用双引号", line_no))
            try:
                value = parse_expression(value_text, line_no)
            except KLError as exc:
                diagnostics.append(Diagnostic("error", exc.message, exc.line))
                index += 1
                continue
            if normalized:
                if mode == "standard":
                    card_labels[normalized] = str(value)
                else:
                    if normalized in fields:
                        diagnostics.append(
                            Diagnostic("warning", f"字段 {key} 重复，后值覆盖前值", line_no)
                        )
                    fields[normalized] = value
                    field_lines[normalized] = line_no
            index += 1
            continue
        if current == "PROCEDURES":
            def_match = re.fullmatch(
                r"(?:def|定义)\s+([A-Za-z_\u4e00-\u9fff][\w\u4e00-\u9fff]*)\s*:?",
                stripped,
            )
            if def_match is None:
                if ":" in stripped:
                    diagnostics.append(
                        Diagnostic("warning", "PROCEDURES 段只认 def 名字，其他字段写在 def 里面", line_no)
                    )
                else:
                    diagnostics.append(Diagnostic("error", "PROCEDURES 段需要 def 名字", line_no))
                index += 1
                continue
            name = def_match.group(1)
            if indent == 0:
                diagnostics.append(Diagnostic("warning", "def 建议缩进 4 个空格", line_no))
            if name in proc_defs:
                diagnostics.append(Diagnostic("warning", f"流程 {name} 重复定义", line_no))
            body, next_index = _parse_procedure_body(lines, index + 1, indent, diagnostics)
            raw = "\n".join(lines[index:next_index]).rstrip()
            proc_defs[name] = {
                "name": name,
                "line": line_no,
                "body": body,
                "raw": raw,
            }
            index = next_index
            continue
        index += 1

    if mode == "card" and "CARD" not in seen:
        diagnostics.append(Diagnostic("error", "缺少 CARD 段，无法识别卡牌数据", 1))
    if mode == "standard" and not sections:
        diagnostics.append(Diagnostic("warning", "语法库为空", 1))

    if mode == "card":
        for key in REQUIRED_FIELDS:
            if key not in fields:
                diagnostics.append(Diagnostic("error", f"CARD 缺少字段 {key}", 1))
        for key in RECOMMENDED_FIELDS:
            if key not in fields:
                diagnostics.append(Diagnostic("warning", f"CARD 建议填写字段 {key}", 1))

        for key, (minimum, maximum) in INTEGER_FIELDS.items():
            if key not in fields:
                continue
            value = fields[key]
            line_no = field_lines.get(key, 0)
            if isinstance(value, bool) or not isinstance(value, int):
                diagnostics.append(Diagnostic("error", f"{key} 必须是整数", line_no))
            elif not minimum <= value <= maximum:
                diagnostics.append(Diagnostic("error", f"{key} 必须在 {minimum}..{maximum} 之间", line_no))
        for key in ("keywords", "related", "procedures"):
            if key in fields and not isinstance(fields[key], list):
                diagnostics.append(
                    Diagnostic("error", f"{key} 必须是列表，例如 [a, b]", field_lines.get(key, 0))
                )
        if "type" in fields:
            fields["type"] = _normalize_type(fields["type"])
            if fields["type"] not in ALLOWED_TYPES:
                diagnostics.append(
                    Diagnostic("error", f"type 无效: {fields['type']!r}", field_lines.get("type", 0))
                )
        if "country" in fields:
            fields["country"] = _normalize_country(fields["country"])
            if fields["country"] not in ALLOWED_COUNTRIES:
                diagnostics.append(
                    Diagnostic("error", f"country 无效: {fields['country']!r}", field_lines.get("country", 0))
                )
        if "rarity" in fields:
            fields["rarity"] = _normalize_rarity(fields["rarity"])
            if fields["rarity"] not in ALLOWED_RARITIES:
                diagnostics.append(
                    Diagnostic("error", f"rarity 无效: {fields['rarity']!r}", field_lines.get("rarity", 0))
                )

        procedure_names = list(proc_defs)
        if isinstance(fields.get("procedures"), list):
            for item in fields["procedures"]:
                if not isinstance(item, str):
                    diagnostics.append(
                        Diagnostic("error", "procedures 里只能写流程名", field_lines.get("procedures", 0))
                    )
                elif item not in proc_defs:
                    diagnostics.append(
                        Diagnostic(
                            "error",
                            f"procedures 引用了不存在的流程 {item}",
                            field_lines.get("procedures", 0),
                        )
                    )
        for proc in proc_defs.values():
            _check_procedure(proc, diagnostics, standard)
        if proc_defs:
            missing_imports = []
            if not any(name == "main" or name.startswith("main.") for name in imports):
                missing_imports.append("main")
            if "kards" not in imports:
                missing_imports.append("kards")
            if missing_imports:
                diagnostics.append(
                    Diagnostic(
                        "warning",
                        f"流程用到了 kards 操作，建议 IMPORT {'、'.join(missing_imports)}",
                        1,
                    )
                )
    else:
        procedure_names = list(proc_defs)

    if mode == "standard":
        card_fields = [
            {"key": key, "label": label, "line": 0}
            for key, label in card_labels.items()
        ]
        cards: list[dict[str, Any]] = []
        result_standard = {
            "fields": card_fields,
            "terms": [
                {
                    "name": item["name"],
                    "label": item["label"],
                    "group": _term_group(item["label"]),
                }
                for item in standard_entries
                if not (item["name"] in SECTION_ALIASES)
            ],
            "sections": sorted(
                {item["name"] for item in standard_entries if item["name"] in SECTION_ALIASES}
            ),
        }
    else:
        name = str(fields.get("name", fields.get("id", "未命名卡牌")))
        procedures_raw = _procedures_text(source)
        card = {
            "name": name,
            "fields": fields,
            "procedures": procedures_raw,
            "imports": imports,
            "dependencies": dependencies,
            "warnings": [item.message for item in diagnostics if item.level == "warning"],
            "definition_lines": {name: proc["line"] for name, proc in proc_defs.items()},
            "procedure_names": procedure_names,
        }
        cards = [card]
        result_standard = standard or {"fields": [], "terms": [], "sections": []}

    if mode == "card" and fields.get("related"):
        related = fields["related"]
        if isinstance(related, list) and any(not isinstance(item, str) for item in related):
            diagnostics.append(
                Diagnostic("error", "related 里只能写卡牌名字符串", field_lines.get("related", 0))
            )

    return {
        "cards": cards,
        "diagnostics": [item.to_dict() for item in diagnostics],
        "sections": sections,
        "imports": imports,
        "fields": fields,
        "procedures": proc_defs,
        "procedure_views": [describe_procedure(procedure) for procedure in proc_defs.values()],
        "standard": result_standard,
        "has_error": any(item.level == "error" for item in diagnostics),
    }


def _term_group(label: str) -> str:
    """从说明文字里取分组，例如 ``触发器：部署`` -> ``触发器``。"""
    for separator in ("：", ":"):
        if separator in label:
            return label.split(separator, 1)[0].strip()
    return "其他"


def _check_procedure(
    procedure: dict[str, Any],
    diagnostics: list[Diagnostic],
    standard: dict[str, Any] | None,
) -> None:
    """检查流程里的触发器、筛选器、执行器写法。"""
    triggers = set(KNOWN_TRIGGERS)
    filters = set(KNOWN_FILTERS)
    if standard:
        for term in standard.get("terms", []):
            if term.get("group") == "触发器":
                triggers.add(str(term.get("name")))
            elif term.get("group") == "筛选器":
                filters.add(str(term.get("name")))

    def visit(statements: list[dict[str, Any]]) -> None:
        for statement in statements:
            if statement.get("kind") == "for":
                visit(statement.get("body", []))
                continue
            key = str(statement.get("key", "")).lower()
            value = statement.get("value")
            line_no = int(statement.get("line", 0))
            if key == "trigger":
                name = _call_name(value) or (value if isinstance(value, str) else "")
                if name not in triggers:
                    diagnostics.append(
                        Diagnostic("warning", f"未知触发器 {name!r}，可用：{', '.join(sorted(triggers))}", line_no)
                    )
            elif key == "filter":
                name = _call_name(value) or (value if isinstance(value, str) else "")
                if name not in filters:
                    diagnostics.append(
                        Diagnostic("warning", f"未知筛选器 {name!r}，可用：{', '.join(sorted(filters))}", line_no)
                    )
            elif key in {"action", "effect", "do"}:
                if isinstance(value, dict) and "call" in value:
                    name = str(value["call"])
                    if name not in {"draw", "伤害", "damage", "discard", "heal"}:
                        diagnostics.append(Diagnostic("warning", f"未知执行器 {name!r}", line_no))

    visit(procedure.get("body", []))


def describe_procedure(procedure: dict[str, Any]) -> dict[str, Any]:
    """把流程整理成傻瓜编辑器能用的结构。

    Args:
        procedure: analyze_s 返回的流程对象

    Returns:
        含 trigger / filter / action / args / simple / raw 的字典
    """
    trigger = ""
    filter_name = ""
    action_name = ""
    arguments: list[Any] = []
    simple = True
    for statement in procedure.get("body", []):
        if statement.get("kind") != "field":
            simple = False
            continue
        key = str(statement.get("key", "")).lower()
        value = statement.get("value")
        if key == "trigger":
            trigger = _call_name(value) or (value if isinstance(value, str) else "")
        elif key == "filter":
            filter_name = _call_name(value) or (value if isinstance(value, str) else "")
        elif key in {"action", "effect", "do"}:
            if isinstance(value, dict) and "call" in value:
                action_name = str(value["call"])
                raw_args = value.get("args", [])
                arguments = list(raw_args) if isinstance(raw_args, list) else []
            else:
                simple = False
        elif key == "note":
            continue
        else:
            simple = False
    for argument in arguments:
        if isinstance(argument, (dict, list)):
            simple = False
    if not trigger or not action_name:
        simple = False
    return {
        "name": str(procedure.get("name", "")),
        "line": int(procedure.get("line", 0)),
        "trigger": trigger,
        "filter": filter_name,
        "action": action_name,
        "args": arguments,
        "simple": simple,
        "raw": "" if simple else str(procedure.get("raw", "")),
    }



def _procedures_text(source: str) -> str:
    """取出 PROCEDURES 段之后的原文，供 Python 注释使用。"""
    match = re.search(r"(?m)^(?:PROCEDURES|流程)\s*:?\s*$", source)
    if match is None:
        return ""
    return source[match.end() :].strip()


def parse_s(source: str) -> list[dict[str, Any]]:
    """解析卡牌 KL，返回卡牌 AST；有错误时抛出首个 KLError。"""
    result = analyze_s(source, mode="card")
    for item in result["diagnostics"]:
        if item["level"] == "error":
            raise KLError(item["message"], int(item["line"]))
    return result["cards"]


def _default_standard() -> dict[str, Any]:
    """返回没有 main.s 时使用的默认语法库。"""
    return {
        "fields": [
            {"key": key, "label": label, "line": 0}
            for key, label in DEFAULT_FIELD_LABELS.items()
        ],
        "terms": [dict(item) for item in DEFAULT_TERMS],
        "sections": sorted(SECTION_NAMES),
        "sources": [],
    }


def _load_standard_json(path: Path) -> dict[str, Any] | None:
    """读取 JSON 语法库。

    Args:
        path: main.json 或 kards.json

    Returns:
        fields / terms / sections，解析失败时为 None
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    fields: list[dict[str, Any]] = []
    terms: list[dict[str, Any]] = []
    sections: set[str] = set()
    raw_fields = data.get("fields")
    if isinstance(raw_fields, dict):
        for key, label in raw_fields.items():
            canonical = FIELD_ALIASES.get(str(key).lower(), str(key))
            fields.append({"key": canonical, "label": str(label), "line": 0})
    raw_terms = data.get("terms")
    if isinstance(raw_terms, list):
        for item in raw_terms:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            if not name:
                continue
            label = str(item.get("label", ""))
            group = str(item.get("group", "")).strip() or _term_group(label)
            terms.append({"name": name, "label": label, "group": group})
    raw_sections = data.get("sections")
    if isinstance(raw_sections, list):
        for section in raw_sections:
            canonical = SECTION_ALIASES.get(str(section))
            if canonical is not None:
                sections.add(canonical)
    return {"fields": fields, "terms": terms, "sections": sections}


def load_standard(root: Path | None) -> dict[str, Any]:
    """读取工作区里的 main.json 与 kards.json，兼容旧 .kls / .s。

    Args:
        root: 工作区根目录，None 时返回默认语法库

    Returns:
        包含 fields / terms / sections / sources 的字典
    """
    if root is None:
        return _default_standard()
    fields: list[dict[str, Any]] = []
    terms: list[dict[str, Any]] = []
    sections: set[str] = set()
    sources: list[str] = []
    pairs = (
        ("main.json", ("main.kls", "main.s")),
        ("kards.json", ("kards.kls", "kards.s")),
    )
    for primary, legacy_names in pairs:
        json_path = root / primary
        if json_path.is_file():
            standard = _load_standard_json(json_path)
            if standard is not None:
                for item in standard["fields"]:
                    if item["key"] not in {entry["key"] for entry in fields}:
                        fields.append(item)
                terms.extend(standard["terms"])
                sections.update(standard["sections"])
                sources.append(primary)
                continue
        for legacy_name in legacy_names:
            path = root / legacy_name
            if not path.is_file():
                continue
            try:
                source = path.read_text(encoding="utf-8")
            except OSError:
                continue
            result = analyze_s(source, mode="standard")
            standard = result.get("standard", {})
            for item in standard.get("fields", []):
                if item["key"] not in {entry["key"] for entry in fields}:
                    fields.append(item)
            terms.extend(standard.get("terms", []))
            sections.update(standard.get("sections", []))
            sources.append(path.name)
            break
    if not fields:
        fields = _default_standard()["fields"]
    if not terms:
        terms = _default_standard()["terms"]
    if not sections:
        sections = set(SECTION_NAMES)
    return {
        "fields": fields,
        "terms": terms,
        "sections": sorted(sections),
        "sources": sources,
    }


def build_procedure_tree(procedure: dict[str, Any]) -> list[dict[str, Any]]:
    """把流程体整理为可 JSON 序列化的语句树。

    Args:
        procedure: analyze_s 返回的流程对象

    Returns:
        语句列表
    """

    def convert(statements: list[dict[str, Any]]) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for statement in statements:
            if statement.get("kind") == "for":
                result.append(
                    {
                        "kind": "for",
                        "count": statement.get("count", 0),
                        "line": statement.get("line", 0),
                        "body": convert(statement.get("body", [])),
                    }
                )
            else:
                result.append(
                    {
                        "kind": "field",
                        "key": statement.get("key", ""),
                        "value": statement.get("value"),
                        "line": statement.get("line", 0),
                    }
                )
        return result

    return convert(procedure.get("body", []))


def diagnostics_text(diagnostics: list[dict[str, Any]]) -> str:
    """把诊断拼成一行文字，便于抛错。"""
    return "；".join(str(item["message"]) for item in diagnostics)


__all__ = [
    "Diagnostic",
    "KLError",
    "analyze_s",
    "build_procedure_tree",
    "describe_procedure",
    "diagnostics_text",
    "lex_line",
    "load_standard",
    "parse_expression",
    "parse_s",
]
