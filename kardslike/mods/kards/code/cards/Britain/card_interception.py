"""拦截"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    Card,
    CardData,
    CardType,
    CombatGround,
    Country,
    Event,
    EventType,
    Procedure,
    Rarity,
)


def enemy_order_on_friendly(card: Card, event: Event, ground: CombatGround) -> bool:
    """
    敌方指令指向友方目标时

    Args:
        card: 自身
        event: 反制窗口事件
        ground: 战斗全局参数

    Returns:
        是否触发
    """
    if card.controller is None or event.player is not card.controller.opponent:
        return False
    if event.card.type is not CardType.ORDER:
        return False
    target = event.dict.get("target")
    return isinstance(target, Card) and target.controller is card.controller


def action(card: Card, event: Event, ground: CombatGround) -> None:
    """
    反制指向友方目标的敌方指令

    Args:
        card: 自身
        event: 反制窗口事件
        ground: 战斗全局参数
    """
    event.dict["countered"] = True


CARD_DATA = CardData(
    type=CardType.COUNTERMEASURE,
    country=Country.BRITAIN,
    cost=1,
    display_name="拦截",
    text="敌方指令指向友方目标时，将其反制。",
    art="interception.png",
    rare=Rarity.STANDARD,
    procedures=[
        Procedure(
            EventType.COUNTER_TARGET,
            enemy_order_on_friendly,
            action,
            any_zone=True,
        )
    ],
)
