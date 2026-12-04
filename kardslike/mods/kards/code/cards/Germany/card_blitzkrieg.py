"""闪电战"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    CombatGround,
    Card,
    CardData,
    CardType,
    Country,
    Event,
    EventType,
    Procedure,
    Rarity,
    Zone,
)

def action(card: Card, event: Event, ground: CombatGround) -> None:
    """前线所有友方单位 +3 攻击并 -1 行动花费。"""
    player = event.player
    for unit in ground.front_line.units:
        if unit.controller is player:
            unit.apply_permanent(at=3)
            unit.operation_cost = max(0, unit.operation_cost - 1)


CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.GERMANY,
    cost=3,
    display_name="闪电战",
    text="使前线所有友方单位获得 +3 攻击力和 -1 行动花费，直到回合结束。",
    art="blitzkrieg.png",
    rare=Rarity.LIMITED,
    procedures=[
        Procedure(
            EventType.USE,
            lambda card, event, ground: event.dict.get("source") is card,
            action,
        )
    ],
)
