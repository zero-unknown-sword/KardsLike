"""HMS 权杖号"""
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
    Zone,
    cards,
)


def enemy_order(card: Card, event: Event, ground: CombatGround) -> bool:
    """
    敌方使用指令时

    Args:
        card: 自身
        event: 反制窗口事件
        ground: 战斗全局参数

    Returns:
        是否触发
    """
    if card.controller is None or event.player is not card.controller.opponent:
        return False
    return event.card.type is CardType.ORDER


def action(card: Card, event: Event, ground: CombatGround) -> None:
    """
    反制该指令, 转换为计划并返回使用者手牌

    Args:
        card: 自身
        event: 反制窗口事件
        ground: 战斗全局参数
    """
    event.dict["countered"] = True
    victim = event.player
    order = event.card
    plan_data = cards.get("kards:card_plan")
    if plan_data is None:
        return
    hand = ground.hands[victim].cards
    replacement = cards.create(plan_data.card_id)
    replacement.owner = victim
    replacement.controller = victim
    replacement.zone = Zone.HAND
    replacement.revealed = False
    if order in hand:
        # 原地转换: 手牌位置不变, 被反制的指令不再进弃牌堆
        hand[hand.index(order)] = replacement
        order.zone = Zone.REMOVED
    elif not ground.hands[victim].add(replacement):
        ground.discard_card(victim, replacement)
    ground.emit(
        Event(
            EventType.CONVERT,
            card=replacement,
            target=order,
            source=card,
            player=victim,
        )
    )


CARD_DATA = CardData(
    type=CardType.COUNTERMEASURE,
    country=Country.BRITAIN,
    cost=2,
    display_name="HMS 权杖号",
    text="敌方使用指令时，将其反制，转换为“计划”并返回手牌。",
    art="hms_sceptre.png",
    rare=Rarity.STANDARD,
    procedures=[
        Procedure(
            EventType.COUNTER_ORDER,
            enemy_order,
            action,
            any_zone=True,
        )
    ],
)
