"""KARDS 标准包 mod"""
from typing import TYPE_CHECKING, Callable, NotRequired, TypedDict

if TYPE_CHECKING:
    from main import BattleGround, Card, Procedure


class VeteranProfile(TypedDict):
    """老兵档案

    存放在 CardData.addition["veteran"] 中, 卡牌实例通过 Card.addition 读取。

    Attributes:
        at: 老兵攻击力
        df: 老兵防御力
        operation_cost: 老兵行动花费
        art: 老兵卡图
        text: 老兵卡面文本
        keywords: 老兵基础关键词
        procedures: 老兵基础效果
        base_procedures: 升级前的基础效果, 用于区分外部赋予的效果
        base_keywords: 升级前的基础关键词
        base_tags: 升级前的基础标签
        on_promote: 升为老兵时额外执行的效果
    """

    at: int
    df: int
    operation_cost: int
    art: str
    text: NotRequired[str]
    keywords: NotRequired[list[str]]
    procedures: NotRequired[list["Procedure"]]
    base_procedures: NotRequired[list["Procedure"]]
    base_keywords: NotRequired[list[str]]
    base_tags: NotRequired[list[str]]
    on_promote: NotRequired["Callable[[Card, BattleGround], None]"]
