"""洛塔组织"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    BattleGround,
    Card,
    CardData,
    CardType,
    Country,
    Event,
    EventType,
    Player,
    Procedure,
    Rarity,
    Zone,
    cards,
)

def action(card: Card, event: Event, ground: BattleGround) -> None:
    player = event.player
    for unit in ground.all_targets():
        if unit.is_unit and unit.controller is player:
            unit.apply_permanent(df=1)
            unit.operation_cost = max(0, unit.operation_cost - 1)


CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.FINLAND,
    cost=2,
    display_name="洛塔组织",
    text="使所有友方单位获得 +1 防御力和 -1 行动花费。",
    art="lotta_svrd.png",
    rare=Rarity.LIMITED,
    procedures=[
        Procedure(
            EventType.USE,
            lambda card, event, ground: event.dict.get("source") is card,
            action,
        )
    ],
)
